"""Private-host contract checks using ONLY fresh externally bootstrapped stores.

Synthetic grants below are setup, not host authority or live identity evidence.
No provider, credential, cloud, real installation or OS ACL is exercised.
"""

from contextlib import closing
from dataclasses import asdict, replace
from datetime import datetime, timezone
import inspect
import json
import os
from pathlib import Path
import shutil
import sqlite3
import threading
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from uuid import uuid4

from fabric_delivery_core import agent_host as host
from fabric_delivery_core import agent_runtime as runtime
from fabric_delivery_core.authorization import (
    AuthorizationDenied, SQLiteAuthorizationStore, sha256_digest,
)
from fabric_delivery_core.dispatch import DispatchProfile, SQLiteDispatchStore
from fabric_delivery_core.registry_dispatch import SQLiteRegistryDispatchStore
from fabric_delivery_core.request_registry import (
    RequestPolicy, RequestRule, SQLiteRequestRegistry,
)
from fabric_delivery_core.spend import (
    PriceCard, SpendBudget, SQLiteSpendStore, maximum_reservation_units,
)
from test_authorization import approval
from test_request_registry import request


class HostSyntheticFixture(unittest.TestCase):
    """Shared inert bootstrap, intentionally independent of old test case setup."""

    def setUp(self):
        root = Path(os.environ.get("TEMP", Path.cwd() / ".test-state"))
        # Never silently fall back to a Windows system temporary directory.
        if root.drive.upper() != "D:":
            root = Path("D:/Fabric-Delivery-OS/.test-state")
        self.directory = root / ("synthetic-host-" + str(uuid4()))
        self.directory.mkdir(parents=True)
        self.addCleanup(shutil.rmtree, self.directory)
        self.input_directory = self.directory / "inputs"
        self.output_directory = self.directory / "outputs"
        self.input_directory.mkdir()
        self.output_directory.mkdir()
        self.now = int(time.time())
        self.runtime_config = runtime.AgentRuntimeConfig(
            endpoint="https://synthetic-host.openai.azure.com",
            deployment="synthetic-model", api_version="2026-01-01",
            tenant_id=str(uuid4()), managed_identity_client_id=str(uuid4()),
            managed_identity_object_id=str(uuid4()), instructions="Synthetic only.",
            max_input_bytes=1024, max_output_tokens=8, max_output_bytes=256,
        )
        self.policy = RequestPolicy(
            "synthetic-installation", "synthetic-solution", "synthetic-v1", 1001,
            (RequestRule("analyze", ("model:invoke", "private:result")),),
            self.now - 30, self.now + 3600,
        )
        self.registry = SQLiteRequestRegistry(self.directory / "registry.sqlite3")
        self.auth = SQLiteAuthorizationStore(self.directory / "authorization.sqlite3")
        self.spend = SQLiteSpendStore(self.directory / "spend.sqlite3")
        self.registry.register_policy(self.policy)
        self.period = datetime.fromtimestamp(self.now, timezone.utc).strftime("%Y-%m")
        self.budget = SpendBudget(
            self.policy.installation_id, self.period, "USD", "synthetic-v1", 10000, 12, 1,
        )
        # Unequal non-unit rates catch settlement that mistakenly uses tokens as money.
        self.price = PriceCard(
            self.runtime_config.deployment, "synthetic-v1", "USD",
            self.now - 30, self.now + 3600, 7, 11,
        )
        self.spend.configure_budget(self.budget)
        self.spend.register_price(self.price)
        self.profile = DispatchProfile(
            runtime.runtime_worker_digest(self.runtime_config), self.budget.digest,
            self.price.digest, self.price.operation, self.price.version,
            self.period, "USD", 12, 1, 30,
        )
        self.prompt = "Synthetic immutable prompt.\r\nUnicode: café."
        self.prompt_bytes = self.prompt.encode("utf-8")
        self.proposed = self.make_request()
        self.prompt_path = self.input_directory / (
            "prompt-" + self.proposed.manifest.input_digest.removeprefix("sha256:") + ".txt"
        )
        self.prompt_path.write_bytes(self.prompt_bytes)
        self.config_data = {
            "schema_version": 1,
            "installation_id": self.policy.installation_id,
            "solution_id": self.policy.solution_id,
            "registry_path": str(self.registry.path),
            "authorization_path": str(self.auth.path),
            "spend_path": str(self.spend.path),
            "outbox_path": str(self.directory / "outbox.sqlite3"),
            "input_directory": str(self.input_directory),
            "output_directory": str(self.output_directory),
            "runtime": asdict(self.runtime_config),
        }
        self.config = self.parse_config()
        self.outbox = self.open_outbox()
        self.binding = self.bootstrap(self.proposed)
        self.ready = self.outbox.enqueue(self.proposed, self.binding, self.profile)
        packet = {
            "text": "SYNTHETIC_UNTRUSTED_PROPOSAL",
            "input_tokens": 3, "output_tokens": 2, "total_tokens": 5,
        }
        self.result = runtime.AgentRuntimeResult(
            **packet, result_digest=sha256_digest(runtime._canonical(packet).encode("utf-8")),
        )

    def make_request(self, **changes):
        value = request(self.policy)
        fields = {
            "action": "analyze", "artifact_digest": None, "environment": None,
            "permitted_effects": ("model:invoke", "private:result"),
            "input_digest": sha256_digest(self.prompt_bytes),
            "execution_profile_digest": self.profile.digest,
            "framework_digest": host.framework_snapshot_digest(),
            "created_at": self.now - 10, "expires_at": self.now + 600,
        }
        return replace(value, manifest=replace(value.manifest, **(fields | changes)))

    def bootstrap(self, proposed):
        """External SYNTHETIC setup only: freeze/authorize/enqueue are NOT host APIs."""
        self.registry.register(proposed)
        binding = replace(
            approval(proposed.manifest), run_id="synthetic-" + str(uuid4()),
            approved_at=self.now - 1, expires_at=self.now + 300,
        )
        self.auth.freeze(proposed.manifest)
        self.auth.authorize(proposed.manifest.request_id, binding)
        return binding

    def parse_config(self, **changes):
        return host.AgentHostConfig.from_json(json.dumps(self.config_data | changes))

    def open_outbox(self):
        return SQLiteRegistryDispatchStore(
            self.directory / "outbox.sqlite3", self.registry, self.auth, self.spend,
        )

    def run_once(self, config=None, request_id=None, **kwargs):
        return host.run_private_analysis_once(
            self.config if config is None else config,
            self.proposed.manifest.request_id if request_id is None else request_id,
            **kwargs,
        )

    def row(self):
        return self.open_outbox().receipt(self.proposed.manifest.request_id)

    def assert_held(self, state):
        row = self.row()
        self.assertEqual(row["state"], state)
        monthly = self.spend.monthly_state(self.policy.installation_id, self.period)
        self.assertEqual(monthly["outstanding_units"], maximum_reservation_units(
            self.price, self.profile.max_tokens, self.profile.max_calls,
        ))
        self.assertEqual(monthly["settled_units"], 0)
        with closing(sqlite3.connect(self.auth.path)) as db:
            self.assertEqual(db.execute(
                "SELECT state FROM requests WHERE request_id=?",
                (self.proposed.manifest.request_id,),
            ).fetchone()[0], "consumed")

    def assert_denied_without_runtime(self, *, config=None, request_id=None, reason=None):
        before = {p.name: p.read_bytes() for p in self.output_directory.iterdir()}
        with patch.object(host, "run_agent_once") as provider:
            with self.assertRaises(host.AgentHostDenied) as error:
                self.run_once(config, request_id)
            provider.assert_not_called()
        self.assertEqual(str(error.exception), error.exception.reason)
        if reason is not None:
            self.assertEqual(error.exception.reason, reason)
        self.assertNotIn(str(self.directory), str(error.exception))
        self.assertEqual(before, {
            p.name: p.read_bytes() for p in self.output_directory.iterdir()
        })
        return error.exception.reason


class AgentHostTests(HostSyntheticFixture):
    def test_success_reopens_real_coordinator_settles_price_and_refuses_replay(self):
        # Any authority preparation inside the host is a contract violation.
        with patch.object(host, "run_agent_once", return_value=self.result) as provider, \
                patch.object(SQLiteRegistryDispatchStore, "enqueue", side_effect=AssertionError), \
                patch.object(SQLiteAuthorizationStore, "freeze", side_effect=AssertionError), \
                patch.object(SQLiteAuthorizationStore, "authorize", side_effect=AssertionError), \
                patch.object(SQLiteRequestRegistry, "register", side_effect=AssertionError):
            result = self.run_once()
        provider.assert_called_once()
        args, kwargs = provider.call_args
        self.assertEqual(args[:5], (
            self.proposed.manifest, self.profile, args[2], self.runtime_config, self.prompt,
        ))
        self.assertEqual(args[2].execution_id, self.ready.execution_id)
        self.assertEqual(args[2].manifest_digest, self.proposed.manifest.digest)
        self.assertEqual(args[2].profile_digest, self.profile.digest)
        row = self.row()
        self.assertEqual(row["state"], "succeeded")
        self.assertEqual(row["execution_id"], self.ready.execution_id)
        self.assertEqual(row["registry_digest"], self.proposed.digest)
        monthly = SQLiteSpendStore(self.spend.path).monthly_state(
            self.policy.installation_id, self.period,
        )
        self.assertEqual(monthly["outstanding_units"], 0)
        self.assertEqual(monthly["settled_units"], maximum_reservation_units(self.price, 5, 1))
        with closing(sqlite3.connect(self.spend.path)) as db:
            settled = db.execute(
                "SELECT state,actual,actual_tokens,actual_calls FROM reservations"
            ).fetchone()
        self.assertEqual(settled, ("settled", 46, 5, 1))
        proposal_path = self.output_directory / (
            "host-" + self.ready.execution_id + ".proposal.json"
        )
        self.assertTrue(proposal_path.is_file())
        proposal = json.loads(proposal_path.read_bytes())
        self.assertIn(self.result.text, json.dumps(proposal))
        self.assertIs(proposal["untrusted"], True)
        self.assertIs(proposal["requires_human_approval"], True)
        self.assertIsInstance(result, host.AgentHostResult)
        self.assertEqual(result.proposal_path, proposal_path)
        self.assertEqual(result.actual_units, 46)
        self.assertEqual((result.input_tokens, result.output_tokens, result.total_tokens,
                          result.actual_calls), (3, 2, 5, 1))
        self.assertTrue(result.receipt_path.is_file())
        self.assertEqual(sha256_digest(proposal_path.read_bytes()), result.proposal_digest)
        receipt = json.loads(result.receipt_path.read_bytes())
        self.assertEqual(receipt["status"], "succeeded")
        self.assertEqual(receipt["committed_job"], row)
        self.assertEqual(receipt["proposal_digest"], result.proposal_digest)
        self.assertEqual(row["result_digest"], result.proposal_digest)
        self.assertNotIn("status", proposal)
        before = {p.name: p.read_bytes() for p in self.output_directory.iterdir()}
        self.assert_denied_without_runtime(reason="host_not_ready")
        self.assertEqual(before, {
            p.name: p.read_bytes() for p in self.output_directory.iterdir()
        })
        self.assertEqual(self.row()["state"], "succeeded")

    def test_public_run_api_accepts_no_grant_claim_or_callback(self):
        self.assertEqual(
            tuple(inspect.signature(host.run_private_analysis_once).parameters),
            ("config", "request_id", "cancellation"),
        )
        for key in ("grant", "approval", "claim", "backend", "callback"):
            with self.subTest(key=key), self.assertRaises(TypeError):
                self.run_once(**{key: object()})
        self.assert_held("ready")

    def test_config_roundtrip_exact_schema_and_no_authority_overrides(self):
        self.assertEqual(host.AgentHostConfig.from_json(self.config.to_json()), self.config)
        invalid = [
            "[]", "null", "{", self.config.to_json()[:-1] + ',"schema_version":1}',
        ]
        for key in self.config_data:
            removed = dict(self.config_data)
            removed.pop(key)
            invalid.append(json.dumps(removed))
        for changes in (
            {"schema_version": 2}, {"schema_version": True},
            {"installation_id": ""}, {"solution_id": None},
            {"trusted": True}, {"backend": "arbitrary"},
            {"grant": asdict(self.binding)}, {"claim": {"ready": True}},
            {"runtime": self.runtime_config.to_json()},
            {"runtime": asdict(self.runtime_config) | {"credential": "CLI"}},
        ):
            invalid.append(json.dumps(self.config_data | changes))
        for value in invalid:
            with self.subTest(value=value[:35]), self.assertRaises((ValueError, TypeError)):
                host.AgentHostConfig.from_json(value)
        self.assert_held("ready")

    def test_missing_request_never_creates_work(self):
        self.assert_denied_without_runtime(request_id=str(uuid4()))
        self.assert_held("ready")
        with closing(sqlite3.connect(self.outbox.path)) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM dispatches").fetchone()[0], 1)

    def test_proposed_request_without_authorized_ready_record_is_refused(self):
        proposed = self.make_request()
        self.registry.register(proposed)
        self.assert_denied_without_runtime(request_id=proposed.manifest.request_id)
        with self.assertRaisesRegex(AuthorizationDenied, "^unknown_request$"):
            self.auth.receipt(proposed.manifest.request_id)
        self.assert_held("ready")

    def test_already_claimed_work_is_not_adopted(self):
        self.outbox.claim(self.proposed, self.binding, self.profile)
        self.assert_denied_without_runtime()
        self.assert_held("claimed")

    def test_registry_revoke_is_rechecked_before_runtime(self):
        self.registry.revoke(self.proposed.manifest.request_id)
        self.assert_denied_without_runtime()
        self.assert_held("ready")
        self.assert_denied_without_runtime(reason="host_request_denied")

    def test_policy_revoke_is_rechecked_before_runtime(self):
        self.registry.revoke_policy(self.policy.digest)
        self.assert_denied_without_runtime()
        self.assert_held("ready")
        self.assert_denied_without_runtime(reason="host_request_denied")

    def test_wrong_installation_and_solution_are_refused(self):
        for key in ("installation_id", "solution_id"):
            with self.subTest(key=key):
                self.assert_denied_without_runtime(config=self.parse_config(
                    **{key: "synthetic-other"},
                ))
        self.assert_held("ready")

    def test_input_binary_digest_is_not_newline_normalized(self):
        self.prompt_path.write_bytes(self.prompt_bytes.replace(b"\r\n", b"\n"))
        self.assert_denied_without_runtime()
        self.assert_held("ready")

    def test_input_missing_invalid_utf8_and_oversized_are_not_dispatched(self):
        self.prompt_path.unlink()
        self.assert_denied_without_runtime()
        for raw in (b"\xff", b"x" * 2048):
            self.prompt_path.write_bytes(raw)
            self.assert_denied_without_runtime()
        self.assert_held("ready")

    def test_changed_runtime_config_and_framework_are_refused(self):
        changed = asdict(replace(self.runtime_config, instructions="Changed synthetic instructions."))
        self.assert_denied_without_runtime(config=self.parse_config(runtime=changed))
        with patch.object(host, "framework_snapshot_digest", return_value=sha256_digest(b"drift")):
            self.assert_denied_without_runtime()
        self.assert_held("ready")

    def test_snapshot_hash_binds_each_actual_package_python_file_without_source_edits(self):
        directory = Path(host.__file__).parent
        sources = sorted(directory.rglob("*.py"), key=lambda p: p.relative_to(directory).as_posix())
        self.assertIn(directory / "agent_host.py", sources)
        self.assertIn(directory / "host_operator.py", sources)
        original_read = Path.read_bytes
        original_digest = host.framework_snapshot_digest()
        expected = {
            "schema_version": 1,
            "sources": [{"path": p.relative_to(directory).as_posix(),
                         "digest": sha256_digest(p.read_bytes())} for p in sources],
        }
        self.assertEqual(original_digest, sha256_digest(runtime._canonical(expected).encode()))
        for source in sources:
            def changed_bytes(path, source=source):
                value = original_read(path)
                return value + b"\n# synthetic snapshot mutation\n" if path == source else value
            with self.subTest(source=source.name), \
                    patch.object(Path, "read_bytes", changed_bytes):
                self.assertNotEqual(host.framework_snapshot_digest(), original_digest)
        self.assertEqual(host.framework_snapshot_digest(), original_digest)

    def test_forged_outbox_bindings_never_reach_runtime_or_settle(self):
        forged = {
            "manifest_digest": sha256_digest(b"forged manifest"),
            "profile_digest": sha256_digest(b"forged profile"),
            "registry_digest": sha256_digest(b"forged registry"),
            "approval": "{}",
            "profile": "{}",
            "reservation_id": str(uuid4()),
        }
        for field, value in forged.items():
            proposed = self.make_request()
            binding = self.bootstrap(proposed)
            self.outbox.enqueue(proposed, binding, self.profile)
            with closing(sqlite3.connect(self.outbox.path)) as db:
                # Column names above are fixed test literals, values are bound parameters.
                db.execute("UPDATE dispatches SET " + field + "=? WHERE request_id=?",
                           (value, proposed.manifest.request_id))
                db.commit()
            with self.subTest(field=field):
                self.assert_denied_without_runtime(request_id=proposed.manifest.request_id)
            self.assertNotEqual(self.open_outbox().receipt(
                proposed.manifest.request_id,
            )["state"], "succeeded")
        with closing(sqlite3.connect(self.spend.path)) as db:
            self.assertEqual(db.execute(
                "SELECT COUNT(*) FROM reservations WHERE state != 'reserved'"
            ).fetchone()[0], 0)

    def test_wrong_action_and_extra_effects_are_refused_even_if_policy_admits_them(self):
        for action, effects in (
            ("build", ("write_code",)),
            ("analyze", ("model:invoke", "private:result", "arbitrary:tool")),
            ("analyze", ("private:result",)),
        ):
            self.policy = replace(
                self.policy, version="synthetic-" + str(uuid4()),
                rules=(RequestRule(action, effects),),
            )
            self.registry.register_policy(self.policy)
            proposed = self.make_request(action=action, permitted_effects=effects)
            binding = self.bootstrap(proposed)
            self.outbox.enqueue(proposed, binding, self.profile)
            with self.subTest(action=action, effects=effects):
                self.assert_denied_without_runtime(request_id=proposed.manifest.request_id)

    def test_malformed_runtime_usage_cannot_settle_money(self):
        for changes in (
            {"input_tokens": None}, {"input_tokens": True}, {"input_tokens": 0},
            {"output_tokens": -1}, {"total_tokens": 4}, {"total_tokens": 2**63},
            {"text": ""}, {"text": "\ud800"},
            {"text": "x" * (self.runtime_config.max_output_bytes + 1)},
            {"result_digest": "not-a-digest"},
        ):
            proposed = self.make_request()
            binding = self.bootstrap(proposed)
            self.outbox.enqueue(proposed, binding, self.profile)
            with self.subTest(changes=tuple(changes)), \
                    patch.object(host, "run_agent_once", return_value=replace(self.result, **changes)):
                with self.assertRaises(host.AgentHostDenied):
                    self.run_once(request_id=proposed.manifest.request_id)
            self.assertEqual(self.open_outbox().receipt(
                proposed.manifest.request_id,
            )["state"], "unknown")
        with closing(sqlite3.connect(self.spend.path)) as db:
            self.assertEqual(db.execute(
                "SELECT COUNT(*) FROM reservations WHERE state != 'reserved'"
            ).fetchone()[0], 0)

    def test_runtime_denial_unknown_usage_and_cancellation_burn_claim_without_refund(self):
        for reason in ("runtime_usage_unknown", "runtime_provider_failed", "runtime_cancelled"):
            # Each subcase needs independent authority; no replay/refresh fixture shortcuts.
            proposed = self.make_request()
            binding = self.bootstrap(proposed)
            ready = self.outbox.enqueue(proposed, binding, self.profile)
            with patch.object(host, "run_agent_once", side_effect=runtime.RuntimeDenied(reason)):
                with self.assertRaises(host.AgentHostDenied):
                    self.run_once(request_id=proposed.manifest.request_id)
            row = self.open_outbox().receipt(proposed.manifest.request_id)
            self.assertEqual(row["state"], "unknown")
            self.assertIsNotNone(row["claim_id"])
            self.assertEqual(row["execution_id"], ready.execution_id)
            with closing(sqlite3.connect(self.spend.path)) as db:
                self.assertEqual(db.execute(
                    "SELECT state,actual FROM reservations WHERE id=?",
                    (row["reservation_id"],),
                ).fetchone(), ("reserved", None))
            self.assert_denied_without_runtime(request_id=proposed.manifest.request_id)

    def test_pre_cancelled_attempt_never_releases_reservation(self):
        cancellation = threading.Event()
        cancellation.set()
        with patch.object(host, "run_agent_once") as provider:
            with self.assertRaises(host.AgentHostDenied):
                self.run_once(cancellation=cancellation)
            provider.assert_not_called()
        self.assert_held("ready")

    def test_cancellation_during_runtime_burns_claim_and_retains_reservation(self):
        cancellation = threading.Event()
        def cancel(*args, **kwargs):
            cancellation.set()
            return self.result
        with patch.object(host, "run_agent_once", side_effect=cancel):
            with self.assertRaises(host.AgentHostDenied):
                self.run_once(cancellation=cancellation)
        self.assert_held("unknown")

    def test_unknown_response_is_not_success_or_zero_usage(self):
        for result in (None, {}, object()):
            # A new ready request for every malformed fixed-runtime response.
            proposed = self.make_request()
            binding = self.bootstrap(proposed)
            self.outbox.enqueue(proposed, binding, self.profile)
            with patch.object(host, "run_agent_once", return_value=result):
                with self.assertRaises(host.AgentHostDenied):
                    self.run_once(request_id=proposed.manifest.request_id)
            self.assertEqual(self.open_outbox().receipt(
                proposed.manifest.request_id,
            )["state"], "unknown")
        self.assertFalse(list(self.output_directory.glob("*.proposal.json")))

    def test_input_changed_during_runtime_cannot_report_success(self):
        def change_input(*args, **kwargs):
            self.prompt_path.write_bytes(b"changed during synthetic runtime")
            return self.result
        with patch.object(host, "run_agent_once", side_effect=change_input):
            with self.assertRaises(host.AgentHostDenied):
                self.run_once()
        self.assert_held("unknown")

    def test_same_byte_input_replacement_during_runtime_is_not_adopted(self):
        def replace_input(*args, **kwargs):
            substitute = self.input_directory / "synthetic-substitute.txt"
            substitute.write_bytes(self.prompt_bytes)
            os.replace(substitute, self.prompt_path)
            return self.result
        with patch.object(host, "run_agent_once", side_effect=replace_input):
            with self.assertRaises(host.AgentHostDenied) as error:
                self.run_once()
        self.assertEqual(error.exception.reason, "host_input_changed")
        self.assertEqual(self.prompt_path.read_bytes(), self.prompt_bytes)
        self.assert_held("unknown")

    def test_framework_changed_during_runtime_retains_hold_and_has_no_receipt(self):
        drift = patch.object(host, "framework_snapshot_digest",
                             return_value=sha256_digest(b"synthetic code drift"))
        self.addCleanup(drift.stop)
        def change_framework(*args, **kwargs):
            drift.start()
            return self.result
        with patch.object(host, "run_agent_once", side_effect=change_framework):
            with self.assertRaises(host.AgentHostDenied) as error:
                self.run_once()
        self.assertEqual(error.exception.reason, "host_framework_changed")
        self.assert_held("unknown")
        self.assertFalse(list(self.output_directory.glob("*.receipt.json")))

    def test_policy_revoked_during_runtime_cannot_report_success(self):
        def revoke_policy(*args, **kwargs):
            self.registry.revoke_policy(self.policy.digest)
            return self.result
        with patch.object(host, "run_agent_once", side_effect=revoke_policy):
            with self.assertRaises(host.AgentHostDenied):
                self.run_once()
        self.assert_held("unknown")

    def test_bound_price_changed_during_runtime_is_not_used_for_settlement(self):
        def change_price(*args, **kwargs):
            forged_card = replace(self.price, token_units=1)
            with closing(sqlite3.connect(self.spend.path)) as db:
                db.execute("UPDATE prices SET card=?,digest=? WHERE operation=? AND version=?",
                           (runtime._canonical(asdict(forged_card)), forged_card.digest,
                            self.price.operation, self.price.version))
                db.commit()
            return self.result
        with patch.object(host, "run_agent_once", side_effect=change_price):
            with self.assertRaises(host.AgentHostDenied) as error:
                self.run_once()
        self.assertEqual(error.exception.reason, "host_binding_changed")
        self.assert_held("unknown")
        self.assertFalse(list(self.output_directory.glob("*.receipt.json")))

    def test_finish_failure_never_reports_success_and_retains_reservation(self):
        with patch.object(host, "run_agent_once", return_value=self.result), \
                patch.object(SQLiteRegistryDispatchStore, "finish", side_effect=OSError(
                    "SYNTHETIC_PRIVATE_STORAGE_FAILURE",
                )):
            with self.assertRaises(host.AgentHostDenied) as error:
                self.run_once()
        self.assertNotIn("SYNTHETIC_PRIVATE_STORAGE_FAILURE", str(error.exception))
        self.assert_held("unknown")
        self.assert_denied_without_runtime()

    def test_proposal_write_failure_never_settles_or_returns_success(self):
        original_write = host._write_exclusive
        def fail_proposal(path, raw):
            if path.name.endswith(".proposal.json"):
                raise OSError("SYNTHETIC_PRIVATE_WRITE_FAILURE")
            original_write(path, raw)
        with patch.object(host, "run_agent_once", return_value=self.result), \
                patch.object(host, "_write_exclusive", fail_proposal):
            with self.assertRaises(host.AgentHostDenied) as error:
                self.run_once()
        self.assertNotIn("SYNTHETIC_PRIVATE_WRITE_FAILURE", str(error.exception))
        self.assert_held("unknown")
        self.assertFalse(list(self.output_directory.glob("*.proposal.json")))

    def test_existing_proposal_is_never_overwritten_or_adopted(self):
        path = self.output_directory / ("host-" + self.ready.execution_id + ".proposal.json")
        original = b"SYNTHETIC_EXISTING_PRIVATE_BYTES"
        path.write_bytes(original)
        with patch.object(host, "run_agent_once", return_value=self.result):
            with self.assertRaises(host.AgentHostDenied):
                self.run_once()
        self.assertEqual(path.read_bytes(), original)
        self.assert_held("unknown")

    def test_wrong_headers_and_legacy_outbox_are_never_initialized(self):
        for version in (0, 1, 99):
            path = self.directory / ("wrong-" + str(version) + ".sqlite3")
            with closing(sqlite3.connect(path)) as db:
                db.execute("PRAGMA user_version=" + str(version))
                db.commit()
            before = path.read_bytes()
            self.assert_denied_without_runtime(config=self.parse_config(outbox_path=str(path)))
            self.assertEqual(path.read_bytes(), before)
        legacy = self.directory / "legacy.sqlite3"
        SQLiteDispatchStore(legacy, self.auth, self.spend)
        before = legacy.read_bytes()
        self.assert_denied_without_runtime(config=self.parse_config(outbox_path=str(legacy)))
        self.assertEqual(legacy.read_bytes(), before)
        self.assert_held("ready")

    def test_missing_database_is_never_created(self):
        for key in ("registry_path", "authorization_path", "spend_path", "outbox_path"):
            path = self.directory / (key + "-missing.sqlite3")
            self.assert_denied_without_runtime(config=self.parse_config(**{key: str(path)}))
            self.assertFalse(path.exists())
        self.assert_held("ready")

    def test_aliased_files_are_refused_without_initializing_or_changing_stores(self):
        before = {p.name: p.read_bytes() for p in self.directory.glob("*.sqlite3")}
        for field in ("registry_path", "spend_path", "outbox_path"):
            with self.subTest(field=field):
                try:
                    config = self.parse_config(**{field: str(self.auth.path)})
                except ValueError:
                    continue  # Lexical configuration rejection is also fail-closed.
                self.assert_denied_without_runtime(config=config)
        self.assertEqual(before, {
            p.name: p.read_bytes() for p in self.directory.glob("*.sqlite3")
        })

    def test_hardlink_alias_is_refused_without_storage_writes(self):
        alias = self.directory / "hardlinked-outbox.sqlite3"
        os.link(self.auth.path, alias)
        before = self.auth.path.read_bytes()
        self.assert_denied_without_runtime(config=self.parse_config(outbox_path=str(alias)))
        self.assertEqual(self.auth.path.read_bytes(), before)
        self.assertEqual(alias.read_bytes(), before)
        self.assert_held("ready")

    def test_synthetic_reparse_attribute_on_file_or_ancestor_is_refused(self):
        original_lstat = Path.lstat
        for target in (self.registry.path, self.directory):
            def reparse(path, target=target):
                record = original_lstat(path)
                if path == target:
                    return SimpleNamespace(
                        st_mode=record.st_mode, st_file_attributes=0x400,
                    )
                return record
            with self.subTest(target=target.name), patch.object(Path, "lstat", reparse), \
                    patch.object(sqlite3, "connect", side_effect=AssertionError(
                        "reparse state must be rejected before SQLite opens",
                    )):
                self.assert_denied_without_runtime(reason="host_files_unsupported")
        self.assert_held("ready")

    def test_existing_journal_sidecars_are_not_recovered_or_deleted(self):
        before = self.registry.path.read_bytes()
        for suffix in ("-journal", "-wal", "-shm"):
            sidecar = Path(str(self.registry.path) + suffix)
            sidecar.write_bytes(b"SYNTHETIC_UNSUPPORTED_SIDECAR")
            self.assert_denied_without_runtime(reason="host_files_unsupported")
            self.assertEqual(sidecar.read_bytes(), b"SYNTHETIC_UNSUPPORTED_SIDECAR")
            sidecar.unlink()
        self.assertEqual(self.registry.path.read_bytes(), before)
        self.assert_held("ready")

    def test_claim_commit_without_return_is_ambiguous_and_never_adopted(self):
        original_claim = host._BoundDispatchStore.claim
        def commit_then_fail(store, *args, **kwargs):
            original_claim(store, *args, **kwargs)
            raise OSError("SYNTHETIC_PRIVATE_CLAIM_AMBIGUITY")
        with patch.object(host._BoundDispatchStore, "claim", commit_then_fail), \
                patch.object(host, "run_agent_once") as provider:
            with self.assertRaises(host.AgentHostDenied) as error:
                self.run_once()
        provider.assert_not_called()
        self.assertEqual(error.exception.reason, "host_completion_ambiguous")
        self.assert_held("claimed")
        self.assert_denied_without_runtime(reason="host_not_ready")

    def test_unknown_marker_storage_failure_cannot_report_success_or_release_hold(self):
        with patch.object(host, "run_agent_once", side_effect=runtime.RuntimeDenied(
            "runtime_usage_unknown",
        )), patch.object(host._BoundDispatchStore, "mark_unknown", side_effect=OSError):
            with self.assertRaises(host.AgentHostDenied) as error:
                self.run_once()
        self.assertEqual(error.exception.reason, "host_completion_ambiguous")
        self.assert_held("claimed")
        self.assert_denied_without_runtime(reason="host_not_ready")

    def test_receipt_write_failure_after_commit_is_ambiguous_not_retryable_success(self):
        original_write = host._write_exclusive
        def fail_receipt(path, raw):
            if path.name.endswith(".receipt.json"):
                raise OSError("SYNTHETIC_PRIVATE_RECEIPT_WRITE_FAILURE")
            original_write(path, raw)
        with patch.object(host, "run_agent_once", return_value=self.result), \
                patch.object(host, "_write_exclusive", fail_receipt):
            with self.assertRaises(host.AgentHostDenied) as error:
                self.run_once()
        self.assertEqual(error.exception.reason, "host_completion_ambiguous")
        self.assertEqual(self.row()["state"], "succeeded")
        monthly = self.spend.monthly_state(self.policy.installation_id, self.period)
        self.assertEqual((monthly["settled_units"], monthly["outstanding_units"]), (46, 0))
        self.assertFalse(list(self.output_directory.glob("*.receipt.json")))
        proposal = json.loads(next(self.output_directory.glob("*.proposal.json")).read_bytes())
        self.assertIs(proposal["untrusted"], True)
        self.assertNotIn("status", proposal)
        self.assert_denied_without_runtime(reason="host_not_ready")

    def test_atomic_finish_rechecks_policy_inside_native_transaction(self):
        original_finish = host._BoundDispatchStore.finish
        def revoke_before_native_finish(store, *args, **kwargs):
            self.registry.revoke_policy(self.policy.digest)
            return original_finish(store, *args, **kwargs)
        with patch.object(host, "run_agent_once", return_value=self.result), \
                patch.object(host._BoundDispatchStore, "finish", revoke_before_native_finish):
            with self.assertRaises(host.AgentHostDenied):
                self.run_once()
        self.assert_held("unknown")
        self.assertFalse(list(self.output_directory.glob("*.receipt.json")))

    def test_nonlocal_or_memory_paths_are_refused_before_sqlite(self):
        for value in ("\\\\synthetic-invalid\\share\\ledger.sqlite3",
                      "//synthetic-invalid/share/ledger.sqlite3", ":memory:"):
            with self.subTest(value=value), \
                    patch.object(sqlite3, "connect", side_effect=AssertionError(
                        "unsupported path must never reach SQLite",
                    )):
                try:
                    config = self.parse_config(registry_path=value)
                except ValueError:
                    continue
                self.assert_denied_without_runtime(config=config)
        self.assert_held("ready")

    def test_readonly_preflight_rejects_wrong_database_headers(self):
        # Independent host tests use no preflight report implementation assumptions.
        with closing(sqlite3.connect(self.registry.path)) as db:
            db.execute("PRAGMA application_id=99")
            db.commit()
        before = self.registry.path.read_bytes()
        self.assert_denied_without_runtime()
        self.assertEqual(self.registry.path.read_bytes(), before)

    def test_denial_reason_is_closed_and_private_values_cannot_be_exception_text(self):
        with self.assertRaises(ValueError):
            host.AgentHostDenied("SYNTHETIC_PRIVATE_UNRECOGNIZED_DETAIL")


if __name__ == "__main__":
    unittest.main()
