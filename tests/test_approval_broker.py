"""Offline broker tests: actual native/OIDC verifiers, synthetic GETs and RSA JWTs."""

from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from copy import deepcopy
from dataclasses import FrozenInstanceError, replace
import json
import os
from pathlib import Path
import socket
import sqlite3
import tempfile
import threading
from unittest.mock import patch
from uuid import uuid4

from fabric_delivery_core import (
    AuthorizationDenied, IssueRevision, RegistryDenied, RegistryRequest, RequestPolicy, RequestRule,
    SQLiteRequestRegistry, sha256_digest,
)
from fabric_delivery_core.approval_broker import (
    ApprovalBrokerDenied, ApprovalRunRegistration, JoinedApprovalObservation,
    SQLiteApprovalBrokerStore,
)
from fabric_delivery_core.github_approval import GitHubNativeApprovalVerifier
from fabric_delivery_core.github_oidc import RegisteredOidcRequest
from test_github_approval import FixtureAPI, NOW
from test_github_oidc import OidcFixture


class SyntheticBrokerFixture(OidcFixture):
    """Reusable fixture without test methods or external authorization decisions."""

    def setUp(self):
        temp_root = Path("D:/Fabric-Delivery-OS/.build/runtime-temp")
        temp_root.mkdir(parents=True, exist_ok=True)
        environment = patch.dict(os.environ, {
            "TEMP": str(temp_root), "TMP": str(temp_root),
            "PYTHONDONTWRITEBYTECODE": "1", "OTEL_SDK_DISABLED": "true",
        })
        environment.start()
        self.addCleanup(environment.stop)
        # Even an accidental fallback from our mocked clients must not use a socket.
        network = patch.object(socket.socket, "connect", side_effect=AssertionError(
            "synthetic broker tests must not use network"
        ))
        network.start()
        self.addCleanup(network.stop)
        directory = tempfile.TemporaryDirectory(prefix="broker-", dir=temp_root)
        self.directory = Path(directory.name)
        self.addCleanup(directory.cleanup)
        super().setUp()
        self.configuration = RequestPolicy(
            self.manifest.installation_id, self.manifest.solution_id,
            "synthetic-analysis-v1", 1001,
            (RequestRule("analyze", ("model:invoke", "private:result")),),
            NOW - 20, NOW + 1000,
        )
        self.manifest = self.configure_manifest(replace(
            self.manifest, action="analyze", artifact_digest=None, environment=None,
            policy_digest=self.configuration.digest,
            permitted_effects=("model:invoke", "private:result"),
        ))
        self.native = replace(
            self.native, action="analyze", target_environment=None,
            policy_digest=self.configuration.digest,
        )
        self.policy = replace(self.policy, native_policy_digest=self.native.digest)
        control_run = replace(
            self.registration.control_run,
            manifest_digest=self.manifest.digest, policy_snapshot_digest=self.native.digest,
        )
        self.registration = RegisteredOidcRequest(control_run, self.policy.digest)
        self.current = RegistryRequest(
            self.manifest, IssueRevision(1001, 42, True, sha256_digest(b"synthetic issue")),
        )
        self.registry = SQLiteRequestRegistry(
            self.directory / "registry.sqlite3", clock=lambda: self.now,
        )
        self.registry.register_policy(self.configuration)
        self.registry.register(self.current)
        self.run_registration = ApprovalRunRegistration(
            self.current, control_run, self.native, self.policy,
        )
        self.api = FixtureAPI(self.native_responses)
        self.native_verifier = GitHubNativeApprovalVerifier(self.api, clock=lambda: self.now)
        self.path = self.directory / "broker.sqlite3"
        self.broker = SQLiteApprovalBrokerStore(
            self.path, self.registry, create=True, clock=lambda: self.now,
        )
        self.broker.register(self.run_registration)
        self.run_path = "/repos/synthetic-owner/synthetic-control/actions/runs/1002"

    def configure_manifest(self, manifest):
        return manifest

    @property
    def request_id(self):
        return self.current.manifest.request_id

    def reopen(self):
        return SQLiteApprovalBrokerStore(
            self.path, self.registry, clock=lambda: self.now,
        )

    def observe(self, *, current=None, token=None, store=None):
        return (self.broker if store is None else store).observe(
            self.request_id, self.current if current is None else current,
            native_verifier=self.native_verifier, oidc_verifier=self.verifier,
            token=self.token() if token is None else token,
        )

    def assert_terminal(self, state="denied"):
        snapshot = self.reopen().inspect(self.request_id)
        self.assertEqual(snapshot.state, state)
        self.assertIsNone(snapshot.receipt)
        self.assertTrue(snapshot.reason)
        before = len(self.api.calls)
        with self.assertRaises(ApprovalBrokerDenied):
            self.observe(store=self.reopen())
        self.assertEqual(len(self.api.calls), before)
        return snapshot


class ApprovalBrokerTests(SyntheticBrokerFixture):
    def test_registration_strict_json_digest_and_no_callback_authority(self):
        registration = self.run_registration
        self.assertEqual(ApprovalRunRegistration.from_json(registration.to_json()), registration)
        reordered = json.dumps(dict(reversed(list(json.loads(registration.to_json()).items()))))
        self.assertEqual(ApprovalRunRegistration.from_json(reordered).digest, registration.digest)
        with self.assertRaises(FrozenInstanceError):
            registration.schema_version = 2
        for text in (
            registration.to_json()[:-1] + ',"approved":true}',
            registration.to_json()[:-1] + ',"schema_version":1}',
            "[]", '{"request":null}',
        ):
            with self.subTest(text=text[:40]), self.assertRaises((ValueError, TypeError)):
                ApprovalRunRegistration.from_json(text)
        self.assertEqual(self.reopen().inspect(self.request_id).registration, registration)
        self.assertEqual(self.reopen().inspect(self.request_id).state, "registered")

    def test_registration_rejects_non_analysis_policy_run_and_request_mismatches(self):
        for change in (
            {"schema_version": True},
            {"request": replace(self.current, manifest=replace(
                self.manifest, action="build", permitted_effects=("write_code",),
            ))},
            {"control_run": replace(self.run_registration.control_run, run_attempt=2)},
            {"control_run": replace(self.run_registration.control_run, request_id=str(uuid4()))},
            {"native_policy": replace(self.native, policy_digest=sha256_digest(b"other"))},
            {"oidc_policy": replace(self.policy, native_policy_digest=sha256_digest(b"other"))},
        ):
            with self.subTest(change=change), self.assertRaises((ValueError, ApprovalBrokerDenied)):
                candidate = replace(self.run_registration, **change)
                self.broker.register(candidate)
        self.assertEqual(self.broker.inspect(self.request_id).state, "registered")

    def test_same_run_attempt_cannot_be_bound_to_a_second_private_request(self):
        current = replace(self.current, manifest=replace(self.manifest, request_id=str(uuid4())))
        self.registry.register(current)
        control = replace(
            self.run_registration.control_run, request_id=current.manifest.request_id,
            manifest_digest=current.manifest.digest,
        )
        candidate = replace(self.run_registration, request=current, control_run=control)
        with self.assertRaises(ApprovalBrokerDenied):
            self.broker.register(candidate)
        self.assertEqual(self.broker.inspect(self.request_id).registration, self.run_registration)

    def test_registration_requires_an_existing_private_registry_request(self):
        current = replace(self.current, manifest=replace(self.manifest, request_id=str(uuid4())))
        control = replace(
            self.run_registration.control_run, request_id=current.manifest.request_id,
            manifest_digest=current.manifest.digest, run_id=1005,
        )
        candidate = replace(self.run_registration, request=current, control_run=control)
        with self.assertRaisesRegex(ApprovalBrokerDenied, "^broker_registry_denied$"):
            self.broker.register(candidate)
        with self.assertRaises(ApprovalBrokerDenied):
            self.broker.inspect(current.manifest.request_id)
        with self.assertRaises(RegistryDenied):
            self.registry.inspect(current.manifest.request_id)
        self.assertEqual(self.api.calls, [])

    def test_actual_join_is_private_bounded_and_cannot_create_a_grant(self):
        token = self.token()
        verify = self.verifier.verify

        def signed_between_native_reads(*args, **kwargs):
            self.assertEqual(sum(path == self.run_path for path, _ in self.api.calls), 2)
            self.assertEqual(args, (
                token, self.manifest, self.registration, self.native, self.policy,
            ))
            with closing(sqlite3.connect(self.path)) as db:
                self.assertEqual(db.execute(
                    "SELECT state FROM approval_runs WHERE request_id=?", (self.request_id,),
                ).fetchone()[0], "evaluating")
            return verify(*args, **kwargs)

        with patch.object(self.verifier, "verify", side_effect=signed_between_native_reads):
            observation = self.observe(token=token)
        snapshot = self.reopen().inspect(self.request_id)
        self.assertEqual(snapshot.state, "observed")
        self.assertEqual(snapshot.observation, observation)
        self.assertEqual(observation.registry_digest, self.current.digest)
        self.assertEqual(observation.registration_digest, self.run_registration.digest)
        self.assertFalse(observation.execution_enabled)
        blockers = tuple(dict.fromkeys(
            observation.native_evidence.execution_blockers
            + observation.oidc_evidence.execution_blockers
        ))
        self.assertEqual(observation.execution_blockers, blockers)
        self.assertLessEqual(observation.expires_at, observation.native_evidence.expires_at)
        self.assertLessEqual(observation.expires_at, observation.oidc_evidence.expires_at)
        self.assertLessEqual(observation.expires_at, self.manifest.expires_at)
        for evidence in (observation, observation.native_evidence, observation.oidc_evidence):
            with self.assertRaises((AuthorizationDenied, ApprovalBrokerDenied)):
                evidence.to_approval_binding()
        self.assertEqual(JoinedApprovalObservation.from_json(observation.to_json()), observation)
        serialized = observation.to_json()
        self.assertNotIn(token, serialized)
        self.assertNotIn("synthetic comment", serialized)
        self.assertNotIn(token.encode("ascii"), self.path.read_bytes())
        self.assertNotIn(b"synthetic comment", self.path.read_bytes())
        self.assertFalse((self.directory / "auth.sqlite3").exists())
        self.assertEqual(self.registry.inspect(self.request_id).state, "proposed")
        # Each existing native verifier reads the run before and after its API sweep.
        self.assertEqual(sum(path == self.run_path for path, _ in self.api.calls), 4)
        self.session.get.assert_called_once()

    def test_join_json_rejects_authority_flags_expiry_and_evidence_substitution(self):
        observation = self.observe()
        for name, value in (
            ("execution_enabled", True), ("execution_blockers", []),
            ("expires_at", observation.expires_at + 1),
        ):
            data = json.loads(observation.to_json())
            data[name] = value
            with self.subTest(field=name), self.assertRaises((ValueError, ApprovalBrokerDenied)):
                JoinedApprovalObservation.from_json(json.dumps(data))
        altered = replace(observation, registry_digest=sha256_digest(b"foreign request"))
        self.assertNotEqual(altered.digest, observation.digest)
        with self.assertRaises(ApprovalBrokerDenied):
            altered.to_approval_binding()
        for text in (
            observation.to_json()[:-1] + ',"schema_version":1}',
            observation.to_json()[:-1] + ',"callback_evidence":{}}', "[]",
        ):
            with self.subTest(text=text[:40]), self.assertRaises((ValueError, TypeError)):
                JoinedApprovalObservation.from_json(text)

    def test_native_review_rejection_pending_bot_and_rerun_burn_intent(self):
        original = deepcopy(self.api.responses)
        changes = (
            (self.run_path + "/approvals", "state", "rejected"),
            (self.run_path + "/approvals", "state", "pending"),
            (self.run_path + "/approvals", "bot", True),
            (self.run_path, "run_attempt", 2),
        )
        for index, (path, field, value) in enumerate(changes):
            with self.subTest(field=field, value=value):
                candidate_path = self.directory / f"review-{index}.sqlite3"
                store = SQLiteApprovalBrokerStore(
                    candidate_path, self.registry, create=True, clock=lambda: self.now,
                )
                store.register(self.run_registration)
                self.api.responses = deepcopy(original)
                if field == "bot":
                    self.api.responses[path][0]["user"]["type"] = "Bot"
                elif isinstance(self.api.responses[path], list):
                    self.api.responses[path][0][field] = value
                else:
                    self.api.responses[path][field] = value
                with self.assertRaises(ApprovalBrokerDenied):
                    self.observe(store=store)
                self.assertEqual(store.inspect(self.request_id).state, "denied")
                self.api.responses = deepcopy(original)
                count = len(self.api.calls)
                with self.assertRaises(ApprovalBrokerDenied):
                    self.observe(store=store)
                self.assertEqual(len(self.api.calls), count)
        self.session.get.assert_not_called()

    def test_bad_signed_context_signature_and_malformed_token_are_terminal(self):
        tokens = (
            "YWJj.YWJj.YWJj", self.token(key=self.key2),
            self.token(dict(self.claims, run_id="9999")),
            self.token(dict(self.claims, exp=NOW - 1)),
        )
        for index, token in enumerate(tokens):
            with self.subTest(index=index):
                store = SQLiteApprovalBrokerStore(
                    self.directory / f"token-{index}.sqlite3", self.registry,
                    create=True, clock=lambda: self.now,
                )
                store.register(self.run_registration)
                with self.assertRaises(ApprovalBrokerDenied):
                    self.observe(token=token, store=store)
                self.assertIn(store.inspect(self.request_id).state, ("denied", "unknown"))
                with self.assertRaises(ApprovalBrokerDenied):
                    self.observe(store=store)

    def test_evaluating_is_durable_before_native_and_interrupt_is_nonresumable(self):
        def interrupted(path, count):
            # Reopening must recognize the burned intent, not restart verification.
            snapshot = self.reopen().inspect(self.request_id)
            self.assertIn(snapshot.state, ("evaluating", "unknown"))
            raise KeyboardInterrupt("synthetic interrupted observation")

        self.api.on_get = interrupted
        with self.assertRaises((KeyboardInterrupt, ApprovalBrokerDenied)):
            self.observe()
        self.assert_terminal("unknown")
        self.session.get.assert_not_called()

    def test_untyped_callback_and_malformed_token_fail_before_intent(self):
        for token in ("not-a-jwt", None, {"approved": True}):
            with self.subTest(token=token), self.assertRaises(ApprovalBrokerDenied):
                self.broker.observe(
                    self.request_id, self.current, native_verifier=self.native_verifier,
                    oidc_verifier=self.verifier, token=token,
                )
            self.assertEqual(self.broker.inspect(self.request_id).state, "registered")
        self.assertEqual(self.api.calls, [])
        self.session.get.assert_not_called()

    def test_second_native_read_detects_api_drift_after_signed_oidc(self):
        verify = self.verifier.verify

        def drift(*args, **kwargs):
            evidence = verify(*args, **kwargs)
            self.api.responses[self.run_path]["status"] = "completed"
            self.api.responses[self.run_path]["conclusion"] = "success"
            return evidence

        with patch.object(self.verifier, "verify", side_effect=drift):
            with self.assertRaises(ApprovalBrokerDenied):
                self.observe()
        self.assert_terminal()

    def test_native_reverification_allows_only_observation_timing_to_change(self):
        verify = self.verifier.verify

        def tick(*args, **kwargs):
            evidence = verify(*args, **kwargs)
            self.now += 1
            return evidence

        with patch.object(self.verifier, "verify", side_effect=tick):
            observation = self.observe()
        self.assertEqual(self.broker.inspect(self.request_id).state, "observed")
        self.assertLessEqual(observation.expires_at, NOW + self.native.evidence_ttl_seconds)

    def test_join_expiry_cannot_outlive_native_run_or_signed_token_age_windows(self):
        for boundary in ("native_run_age", "oidc_token_age"):
            with self.subTest(boundary=boundary):
                native = replace(
                    self.native, max_run_age_seconds=10,
                ) if boundary == "native_run_age" else self.native
                oidc = replace(
                    self.policy, native_policy_digest=native.digest,
                    max_token_age_seconds=6 if boundary == "oidc_token_age" else 300,
                )
                control = replace(
                    self.run_registration.control_run, policy_snapshot_digest=native.digest,
                )
                registration = replace(
                    self.run_registration, control_run=control,
                    native_policy=native, oidc_policy=oidc,
                )
                store = SQLiteApprovalBrokerStore(
                    self.directory / f"age-{boundary}.sqlite3", self.registry,
                    create=True, clock=lambda: self.now,
                )
                store.register(registration)
                observation = self.observe(store=store)
                self.assertEqual(observation.expires_at, NOW + 1)
                self.assertLessEqual(
                    observation.expires_at, control.dispatched_at + native.max_run_age_seconds,
                )
                self.assertLessEqual(
                    observation.expires_at,
                    observation.oidc_evidence.issued_at + oidc.max_token_age_seconds,
                )

    def test_current_input_drift_denies_before_any_verifier(self):
        changed = replace(self.current, manifest=replace(
            self.manifest, input_digest=sha256_digest(b"changed private input"),
        ))
        with self.assertRaises(ApprovalBrokerDenied):
            self.observe(current=changed)
        self.api.calls.clear()
        with self.assertRaises(ApprovalBrokerDenied):
            self.observe()
        self.assertEqual(self.api.calls, [])
        self.session.get.assert_not_called()
        self.assertEqual(self.registry.inspect(self.request_id).state, "invalidated")

    def test_post_oidc_policy_revocation_denies_join(self):
        verify = self.verifier.verify

        def revoke(*args, **kwargs):
            evidence = verify(*args, **kwargs)
            self.registry.revoke_policy(self.configuration.digest)
            return evidence

        with patch.object(self.verifier, "verify", side_effect=revoke):
            with self.assertRaises(ApprovalBrokerDenied):
                self.observe()
        self.assert_terminal()

    def test_post_oidc_private_input_invalidation_denies_join(self):
        verify = self.verifier.verify
        changed = replace(self.current, manifest=replace(
            self.manifest, input_digest=sha256_digest(b"post-verification changed input"),
        ))

        def invalidate(*args, **kwargs):
            evidence = verify(*args, **kwargs)
            with self.assertRaises(RegistryDenied):
                self.registry.revalidate(changed)
            return evidence

        with patch.object(self.verifier, "verify", side_effect=invalidate):
            with self.assertRaises(ApprovalBrokerDenied):
                self.observe()
        self.assert_terminal()
        self.assertEqual(self.registry.inspect(self.request_id).state, "invalidated")

    def test_duplicate_observe_race_has_one_join_and_never_reverifies(self):
        other = self.reopen()
        barrier = threading.Barrier(2)

        def competing(store):
            barrier.wait(timeout=10)
            try:
                return "joined", self.observe(store=store).digest
            except ApprovalBrokerDenied as error:
                return "denied", error.reason

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(competing, (self.broker, other)))
        self.assertEqual(sorted(value[0] for value in results), ["denied", "joined"])
        self.assertEqual(sum(path == self.run_path for path, _ in self.api.calls), 4)
        self.assertEqual(self.reopen().inspect(self.request_id).state, "observed")

    def test_actual_signed_same_jti_cannot_join_a_different_registered_run(self):
        first = self.observe()
        current = replace(self.current, manifest=replace(self.manifest, request_id=str(uuid4())))
        self.registry.register(current)
        run = replace(
            self.run_registration.control_run, request_id=current.manifest.request_id,
            manifest_digest=current.manifest.digest, run_id=1005,
        )
        registration = replace(self.run_registration, request=current, control_run=run)
        self.broker.register(registration)
        second_run_path = self.run_path.replace("1002", "1005")
        for path, response in list(self.api.responses.items()):
            if path.startswith(self.run_path):
                self.api.responses[path.replace(self.run_path, second_run_path)] = deepcopy(response)
        self.api.responses[second_run_path]["id"] = 1005
        same_jti = self.token(dict(self.claims, run_id="1005"))
        with self.assertRaises(ApprovalBrokerDenied) as error:
            self.broker.observe(
                current.manifest.request_id, current,
                native_verifier=self.native_verifier, oidc_verifier=self.verifier,
                token=same_jti,
            )
        self.assertEqual(error.exception.reason, "broker_token_replayed")
        self.assertEqual(self.broker.inspect(current.manifest.request_id).state, "denied")
        self.assertEqual(self.broker.inspect(self.request_id).observation, first)
        with closing(sqlite3.connect(self.path)) as db:
            self.assertEqual(db.execute(
                "SELECT COUNT(*) FROM approval_runs WHERE observation IS NOT NULL",
            ).fetchone()[0], 1)

    def test_tampered_registration_and_join_digests_fail_closed(self):
        original = self.run_registration.to_json()
        with closing(sqlite3.connect(self.path)) as db:
            data = json.loads(original)
            data["oidc_policy"]["audience"] = "urn:synthetic:tampered"
            db.execute(
                "UPDATE approval_runs SET registration=? WHERE request_id=?",
                (json.dumps(data), self.request_id),
            )
            db.commit()
        with self.assertRaisesRegex(ApprovalBrokerDenied, "^broker_record_corrupt$"):
            self.observe()
        self.assertEqual(self.api.calls, [])
        self.session.get.assert_not_called()
        with closing(sqlite3.connect(self.path)) as db:
            db.execute(
                "UPDATE approval_runs SET registration=? WHERE request_id=?",
                (original, self.request_id),
            )
            db.commit()
        self.observe()
        with closing(sqlite3.connect(self.path)) as db:
            db.execute(
                "UPDATE approval_runs SET observation_digest=? WHERE request_id=?",
                (sha256_digest(b"tampered digest"), self.request_id),
            )
            db.commit()
        with self.assertRaisesRegex(ApprovalBrokerDenied, "^broker_record_corrupt$"):
            self.reopen().inspect(self.request_id)

    def test_missing_foreign_aliased_and_replaced_metadata_fail_closed(self):
        missing = self.directory / "missing.sqlite3"
        with self.assertRaises(ApprovalBrokerDenied):
            SQLiteApprovalBrokerStore(missing, self.registry)
        self.assertFalse(missing.exists())
        with self.assertRaises(ApprovalBrokerDenied):
            SQLiteApprovalBrokerStore(self.registry.path, self.registry, create=True)
        foreign = self.directory / "foreign.sqlite3"
        with closing(sqlite3.connect(foreign)) as db:
            db.execute("CREATE TABLE foreign_data(value TEXT)")
            db.commit()
        with self.assertRaises(ApprovalBrokerDenied):
            SQLiteApprovalBrokerStore(foreign, self.registry)
        retained = self.directory / "retained.sqlite3"
        self.path.rename(retained)
        self.path.write_bytes(retained.read_bytes())
        with self.assertRaises(ApprovalBrokerDenied):
            self.broker.inspect(self.request_id)
        self.api.calls.clear()
        with self.assertRaises(ApprovalBrokerDenied):
            self.observe()
        self.assertEqual(self.api.calls, [])
