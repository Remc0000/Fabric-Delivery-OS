"""One-attempt fifth-file handoff, with externally supplied SYNTHETIC grants only."""

from concurrent.futures import ThreadPoolExecutor
from contextlib import closing, contextmanager
from dataclasses import asdict, replace
from datetime import datetime, timezone
import json
import sqlite3
import threading
from unittest.mock import patch
from uuid import uuid4

from fabric_delivery_core import agent_host as host
from fabric_delivery_core import agent_runtime as runtime
from fabric_delivery_core.authorization import (
    ApprovalBinding, AuthorizationDenied, SQLiteAuthorizationStore, sha256_digest,
)
from fabric_delivery_core.approval_broker import ApprovalBrokerDenied, SQLiteApprovalBrokerStore
from fabric_delivery_core.approval_handoff import enqueue_external_approval
from fabric_delivery_core.dispatch import DispatchDenied, DispatchProfile
from fabric_delivery_core.registry_dispatch import SQLiteRegistryDispatchStore
from fabric_delivery_core.request_registry import SQLiteRequestRegistry
from fabric_delivery_core.spend import PriceCard, SpendBudget, SQLiteSpendStore
from test_approval_broker import NOW, SyntheticBrokerFixture


class SyntheticHandoffFixture(SyntheticBrokerFixture):
    def configure_manifest(self, manifest):
        self.runtime_config = runtime.AgentRuntimeConfig(
            endpoint="https://synthetic-host.openai.azure.com",
            deployment="synthetic-model", api_version="2026-01-01",
            tenant_id=str(uuid4()), managed_identity_client_id=str(uuid4()),
            managed_identity_object_id=str(uuid4()), instructions="Synthetic only.",
            max_input_bytes=1024, max_output_tokens=8, max_output_bytes=256,
        )
        self.auth = SQLiteAuthorizationStore(
            self.directory / "auth.sqlite3", clock=lambda: self.now,
        )
        self.spend = SQLiteSpendStore(
            self.directory / "spend.sqlite3", clock=lambda: self.now,
        )
        self.period = datetime.fromtimestamp(NOW, timezone.utc).strftime("%Y-%m")
        budget = SpendBudget(
            manifest.installation_id, self.period, "USD", "synthetic-v1", 10000, 12, 1,
        )
        self.price = PriceCard(
            self.runtime_config.deployment, "synthetic-v1", "USD",
            NOW - 10, NOW + 1000, 7, 11,
        )
        self.spend.configure_budget(budget)
        self.spend.register_price(self.price)
        self.profile = DispatchProfile(
            runtime.runtime_worker_digest(self.runtime_config), budget.digest,
            self.price.digest, self.price.operation, self.price.version,
            self.period, "USD", 12, 1, 20,
        )
        self.prompt = "Synthetic immutable private analysis prompt: café."
        return replace(
            manifest, execution_profile_digest=self.profile.digest,
            framework_digest=host.framework_snapshot_digest(),
            input_digest=sha256_digest(self.prompt.encode("utf-8")),
        )

    def setUp(self):
        super().setUp()
        self.coordinator = SQLiteRegistryDispatchStore(
            self.directory / "queue.sqlite3", self.registry, self.auth, self.spend,
            clock=lambda: self.now,
        )

    def external_binding(self, observation, **changes):
        """Only this test setup supplies authority; the broker never does."""
        return ApprovalBinding(**({
            "manifest_digest": self.manifest.digest,
            "control_repository_id": str(self.native.repository_id),
            "control_workflow_digest": self.native.workflow_digest,
            "run_id": str(self.run_registration.control_run.run_id),
            "run_attempt": 1,
            "gate_environment": self.native.gate_environment,
            "approval_evidence_digest": observation.digest,
            "approved_at": observation.observed_at,
            "expires_at": observation.expires_at,
        } | changes))

    def externally_authorize(self, binding):
        self.auth.freeze(self.manifest)
        self.auth.authorize(self.request_id, binding)

    def enqueue(self, binding, *, store=None, current=None, coordinator=None):
        return enqueue_external_approval(
            self.broker if store is None else store,
            self.current if current is None else current, binding, self.profile,
            self.coordinator if coordinator is None else coordinator,
        )

    def no_enqueue(self):
        with closing(sqlite3.connect(self.auth.path)) as db:
            rows = db.execute("SELECT state FROM requests").fetchall()
        self.assertTrue(all(row[0] in ("pending", "authorized") for row in rows))
        self.assertEqual(self.spend.monthly_state(
            self.manifest.installation_id, self.period,
        )["outstanding_units"], 0)
        with self.assertRaises(DispatchDenied):
            self.coordinator.receipt(self.request_id)


class ApprovalHandoffTests(SyntheticHandoffFixture):
    def test_external_authorized_join_handoff_exactly_once_without_new_authority(self):
        with patch.object(SQLiteAuthorizationStore, "freeze", side_effect=AssertionError), \
                patch.object(SQLiteAuthorizationStore, "authorize", side_effect=AssertionError):
            observation = self.observe()
        binding = self.external_binding(observation)
        self.externally_authorize(binding)
        with patch.object(SQLiteAuthorizationStore, "freeze", side_effect=AssertionError), \
                patch.object(SQLiteAuthorizationStore, "authorize", side_effect=AssertionError), \
                patch.object(SQLiteRequestRegistry, "register", side_effect=AssertionError):
            receipt = self.enqueue(binding)
        snapshot = self.reopen().inspect(self.request_id)
        self.assertEqual(snapshot.state, "prepared")
        self.assertEqual(snapshot.receipt, receipt)
        self.assertEqual(self.auth.receipt(self.request_id), receipt)
        self.assertEqual(self.coordinator.receipt(self.request_id)["state"], "ready")
        self.assertEqual(self.coordinator.receipt(self.request_id)["registry_digest"], self.current.digest)
        self.assertEqual(len({
            self.path, self.registry.path, self.auth.path, self.spend.path, self.coordinator.path,
        }), 5)
        with patch.object(self.coordinator, "enqueue", side_effect=AssertionError):
            with self.assertRaises(ApprovalBrokerDenied):
                self.enqueue(binding, store=self.reopen())
        self.assertEqual(self.reopen().inspect(self.request_id).receipt, receipt)

    def test_no_authdb_request_or_pending_grant_cannot_be_promoted(self):
        for state in ("missing", "pending"):
            with self.subTest(state=state):
                store = SQLiteApprovalBrokerStore(
                    self.directory / f"auth-{state}.sqlite3", self.registry,
                    create=True, clock=lambda: self.now,
                )
                store.register(self.run_registration)
                observation = self.observe(store=store)
                binding = self.external_binding(observation)
                if state == "pending":
                    self.auth.freeze(self.manifest)
                with patch.object(SQLiteAuthorizationStore, "freeze", side_effect=AssertionError), \
                        patch.object(SQLiteAuthorizationStore, "authorize", side_effect=AssertionError):
                    with self.assertRaises((ApprovalBrokerDenied, AuthorizationDenied)):
                        self.enqueue(binding, store=store)
                self.no_enqueue()
                self.assertEqual(store.inspect(self.request_id).state, "unknown")
                with closing(sqlite3.connect(self.auth.path)) as db:
                    self.assertEqual(db.execute("SELECT COUNT(*) FROM requests").fetchone()[0],
                                     int(state == "pending"))

    def test_native_oidc_join_and_json_are_never_handoff_grants(self):
        observation = self.observe()
        for untrusted in (
            observation, observation.native_evidence, observation.oidc_evidence,
            observation.to_json(), {"approved": True},
        ):
            with self.subTest(value=type(untrusted).__name__):
                with self.assertRaises(ApprovalBrokerDenied):
                    self.enqueue(untrusted)
                self.no_enqueue()
        self.assertEqual(self.reopen().inspect(self.request_id).state, "observed")

    def test_external_grant_exact_evidence_context_and_ttl_are_required(self):
        observation = self.observe()
        binding = self.external_binding(observation)
        for changes in (
            {"approval_evidence_digest": sha256_digest(b"standalone native")},
            {"manifest_digest": sha256_digest(b"other manifest")},
            {"control_repository_id": "9999"},
            {"control_workflow_digest": sha256_digest(b"other workflow")},
            {"run_id": "9999"}, {"run_attempt": 2},
            {"gate_environment": "authorize-production"},
            {"expires_at": observation.expires_at + 1},
        ):
            with self.subTest(changes=changes):
                with patch.object(self.coordinator, "enqueue", side_effect=AssertionError):
                    with self.assertRaises(ApprovalBrokerDenied):
                        self.enqueue(replace(binding, **changes))
                self.assertEqual(self.broker.inspect(self.request_id).state, "observed")
            self.no_enqueue()

    def test_revoked_current_policy_does_not_enqueue(self):
        observation = self.observe()
        binding = self.external_binding(observation)
        self.externally_authorize(binding)
        self.registry.revoke_policy(self.configuration.digest)
        with self.assertRaises(ApprovalBrokerDenied):
            self.enqueue(binding)
        self.no_enqueue()

    def test_expired_observation_cannot_be_refreshed_for_handoff(self):
        observation = self.observe()
        binding = self.external_binding(observation)
        self.externally_authorize(binding)
        self.now = observation.expires_at
        with patch.object(self.coordinator, "enqueue", side_effect=AssertionError):
            with self.assertRaises(ApprovalBrokerDenied):
                self.enqueue(binding)
        self.no_enqueue()
        with self.assertRaises(ApprovalBrokerDenied):
            self.observe()

    def test_fifth_file_is_preparing_before_four_file_enqueue_and_failure_is_unknown(self):
        observation = self.observe()
        binding = self.external_binding(observation)
        self.externally_authorize(binding)

        def fail(*args, **kwargs):
            snapshot = self.reopen().inspect(self.request_id)
            self.assertIn(snapshot.state, ("preparing", "unknown"))
            raise RuntimeError("synthetic failure before native enqueue")

        with patch.object(self.coordinator, "enqueue", side_effect=fail):
            with self.assertRaises((ApprovalBrokerDenied, RuntimeError)):
                self.enqueue(binding)
        snapshot = self.reopen().inspect(self.request_id)
        self.assertEqual(snapshot.state, "unknown")
        self.assertIsNone(snapshot.receipt)
        self.no_enqueue()
        with patch.object(self.coordinator, "enqueue", side_effect=AssertionError):
            with self.assertRaises(ApprovalBrokerDenied):
                self.enqueue(binding, store=self.reopen())

    def test_failure_after_four_file_commit_never_adopts_refunds_or_retries(self):
        observation = self.observe()
        binding = self.external_binding(observation)
        self.externally_authorize(binding)
        enqueue = self.coordinator.enqueue
        committed = []

        def commit_then_fail(*args, **kwargs):
            committed.append(enqueue(*args, **kwargs))
            raise RuntimeError("synthetic lost receipt after four-file commit")

        with patch.object(self.coordinator, "enqueue", side_effect=commit_then_fail):
            with self.assertRaises((ApprovalBrokerDenied, RuntimeError)):
                self.enqueue(binding)
        self.assertEqual(len(committed), 1)
        snapshot = self.reopen().inspect(self.request_id)
        self.assertEqual(snapshot.state, "unknown")
        self.assertIsNone(snapshot.receipt)
        self.assertEqual(self.auth.receipt(self.request_id), committed[0])
        self.assertEqual(self.coordinator.receipt(self.request_id)["state"], "ready")
        outstanding = self.spend.monthly_state(
            self.manifest.installation_id, self.period,
        )["outstanding_units"]
        self.assertGreater(outstanding, 0)
        with patch.object(self.coordinator, "enqueue", side_effect=AssertionError):
            with self.assertRaises(ApprovalBrokerDenied):
                self.enqueue(binding, store=self.reopen())
        self.assertEqual(self.spend.monthly_state(
            self.manifest.installation_id, self.period,
        )["outstanding_units"], outstanding)

    def test_competing_handoffs_have_one_four_file_commit(self):
        observation = self.observe()
        binding = self.external_binding(observation)
        self.externally_authorize(binding)
        other = self.reopen()
        barrier = threading.Barrier(2)

        def competing(store):
            barrier.wait(timeout=10)
            try:
                return "prepared", self.enqueue(binding, store=store)
            except ApprovalBrokerDenied as error:
                return "denied", error.reason

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(competing, (self.broker, other)))
        self.assertEqual(sorted(value[0] for value in results), ["denied", "prepared"])
        self.assertEqual(self.coordinator.receipt(self.request_id)["state"], "ready")
        with closing(sqlite3.connect(self.spend.path)) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM reservations").fetchone()[0], 1)

    def test_metadata_completion_commit_exception_remains_unknown_without_adoption(self):
        observation = self.observe()
        binding = self.external_binding(observation)
        self.externally_authorize(binding)
        enqueue = self.coordinator.enqueue
        transaction = self.broker._transaction
        fail_after_commit = [False]
        committed = []

        def confirm_enqueue(*args, **kwargs):
            receipt = enqueue(*args, **kwargs)
            committed.append(receipt)
            fail_after_commit[0] = True
            return receipt

        @contextmanager
        def lose_completion_ack(*args, **kwargs):
            with transaction(*args, **kwargs) as db:
                yield db
            if fail_after_commit[0]:
                fail_after_commit[0] = False
                raise OSError("synthetic metadata commit acknowledgement lost")

        with patch.object(self.coordinator, "enqueue", side_effect=confirm_enqueue), \
                patch.object(self.broker, "_transaction", side_effect=lose_completion_ack):
            with self.assertRaisesRegex(ApprovalBrokerDenied, "^broker_completion_unknown$"):
                self.enqueue(binding)
        snapshot = self.reopen().inspect(self.request_id)
        self.assertEqual(snapshot.state, "unknown")
        self.assertEqual(snapshot.reason, "broker_completion_unknown")
        self.assertEqual(self.auth.receipt(self.request_id), committed[0])
        self.assertEqual(self.coordinator.receipt(self.request_id)["state"], "ready")
        # A retained confirmed receipt is forensic metadata, NEVER adoption permission.
        self.assertEqual(snapshot.receipt, committed[0])
        held = self.spend.monthly_state(self.manifest.installation_id, self.period)
        self.assertGreater(held["outstanding_units"], 0)
        self.assertEqual(held["settled_units"], 0)
        with patch.object(self.coordinator, "enqueue", side_effect=AssertionError):
            with self.assertRaises(ApprovalBrokerDenied):
                self.enqueue(binding, store=self.reopen())
        self.assertEqual(self.spend.monthly_state(self.manifest.installation_id, self.period), held)

    def test_foreign_registry_and_metadata_outbox_alias_are_refused(self):
        observation = self.observe()
        binding = self.external_binding(observation)
        self.externally_authorize(binding)
        foreign_registry = SQLiteRequestRegistry(
            self.directory / "foreign-registry.sqlite3", clock=lambda: self.now,
        )
        foreign_registry.register_policy(self.configuration)
        foreign_registry.register(self.current)
        foreign = SQLiteRegistryDispatchStore(
            self.directory / "foreign-queue.sqlite3", foreign_registry,
            self.auth, self.spend, clock=lambda: self.now,
        )
        with self.assertRaises(ApprovalBrokerDenied):
            self.enqueue(binding, coordinator=foreign)
        original = self.broker.path
        try:
            self.broker.path = self.coordinator.path
            with self.assertRaises(ApprovalBrokerDenied):
                self.enqueue(binding)
        finally:
            self.broker.path = original
        self.no_enqueue()

    def test_join_handoff_feeds_existing_private_host_and_confirms_terminal_proposal(self):
        """End-to-end software proof, mocking only the fixed runtime model boundary."""
        observation = self.observe()
        binding = self.external_binding(observation)
        self.externally_authorize(binding)
        with patch.object(SQLiteAuthorizationStore, "freeze", side_effect=AssertionError), \
                patch.object(SQLiteAuthorizationStore, "authorize", side_effect=AssertionError):
            ready = self.enqueue(binding)
        inputs = self.directory / "inputs"
        outputs = self.directory / "outputs"
        inputs.mkdir()
        outputs.mkdir()
        (inputs / (
            "prompt-" + self.manifest.input_digest.removeprefix("sha256:") + ".txt"
        )).write_bytes(self.prompt.encode("utf-8"))
        config = host.AgentHostConfig.from_json(json.dumps({
            "schema_version": 1,
            "installation_id": self.manifest.installation_id,
            "solution_id": self.manifest.solution_id,
            "registry_path": str(self.registry.path),
            "authorization_path": str(self.auth.path),
            "spend_path": str(self.spend.path),
            "outbox_path": str(self.coordinator.path),
            "input_directory": str(inputs), "output_directory": str(outputs),
            "runtime": asdict(self.runtime_config),
        }))
        packet = {
            "text": "SYNTHETIC_UNTRUSTED_PROPOSAL",
            "input_tokens": 3, "output_tokens": 2, "total_tokens": 5,
        }
        runtime_result = runtime.AgentRuntimeResult(
            **packet, result_digest=sha256_digest(runtime._canonical(packet).encode("utf-8")),
        )
        with patch.object(host, "run_agent_once", return_value=runtime_result) as provider, \
                patch("time.time", return_value=NOW), \
                patch("time.time_ns", return_value=NOW * 1_000_000_000), \
                patch.object(SQLiteRegistryDispatchStore, "enqueue", side_effect=AssertionError), \
                patch.object(SQLiteAuthorizationStore, "freeze", side_effect=AssertionError), \
                patch.object(SQLiteAuthorizationStore, "authorize", side_effect=AssertionError), \
                patch.object(SQLiteRequestRegistry, "register", side_effect=AssertionError):
            result = host.run_private_analysis_once(config, self.request_id)
        provider.assert_called_once()
        args, _ = provider.call_args
        self.assertEqual(args[:5], (
            self.manifest, self.profile, args[2], self.runtime_config, self.prompt,
        ))
        self.assertEqual(args[2].execution_id, ready.execution_id)
        row = self.coordinator.receipt(self.request_id)
        self.assertEqual(row["state"], "succeeded")
        self.assertEqual(row["execution_id"], ready.execution_id)
        self.assertEqual(row["registry_digest"], self.current.digest)
        self.assertEqual(self.reopen().inspect(self.request_id).receipt, ready)
        monthly = self.spend.monthly_state(self.manifest.installation_id, self.period)
        self.assertEqual(monthly["outstanding_units"], 0)
        self.assertEqual(monthly["settled_units"], 46)
        self.assertEqual((result.actual_units, result.total_tokens, result.actual_calls), (46, 5, 1))
        proposal = json.loads(result.proposal_path.read_bytes())
        self.assertIs(proposal["untrusted"], True)
        self.assertIs(proposal["requires_human_approval"], True)
        self.assertIn(runtime_result.text, json.dumps(proposal))
        self.assertEqual(sha256_digest(result.proposal_path.read_bytes()), result.proposal_digest)
        self.assertEqual(row["result_digest"], result.proposal_digest)
        receipt = json.loads(result.receipt_path.read_bytes())
        self.assertEqual(receipt["status"], "succeeded")
        self.assertEqual(receipt["committed_job"], row)
        with patch.object(host, "run_agent_once", side_effect=AssertionError), \
                patch("time.time", return_value=NOW), \
                patch("time.time_ns", return_value=NOW * 1_000_000_000):
            with self.assertRaises(host.AgentHostDenied):
                host.run_private_analysis_once(config, self.request_id)
