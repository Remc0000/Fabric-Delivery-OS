"""Disposable local lineage with real synthetic signatures, never enrollment."""

from contextlib import ExitStack, closing
from dataclasses import replace
import hashlib
import json
import multiprocessing
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch
from uuid import uuid4

from fabric_delivery_authority import AuthorityVerificationBundle, ScopeVerificationBundle
from fabric_delivery_authority._records import _bytes, _canonical_bytes, _hash
from fabric_delivery_authority_state import AuthorityStateDenied, AuthorityStateStore
from fabric_delivery_ceremony_state import CeremonyStateStore
from fabric_delivery_enrollment import creation_challenge
import fabric_delivery_authority_state._state as base
import test_authority_state as old_state_tests
import test_authority_verifier as authority_tests
import test_enrollment_verifier as enrollment_tests


def _scope_worker(path, store_id, identities, challenge_id, bundle, context, ready, start, output):
    with ExitStack() as stack:
        guards = old_state_tests._guards(stack)
        stack.enter_context(patch.object(base, "_now", return_value=context.now))
        store = CeremonyStateStore.open(Path(path), store_id, identities)
        ready.put("ready")
        if not start.wait(30):
            raise AssertionError("Synthetic race start missing")
        try:
            result = store.consume_fresh_scope(challenge_id, bundle, context)
            output.put(("consumed", result.post_count))
        except AuthorityStateDenied as exc:
            output.put((exc.reason, None))
        for guard in guards:
            guard.assert_not_called()


class CeremonyStateTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        self.guards = old_state_tests._guards(self.stack)
        self.clock = self.stack.enter_context(patch.object(base, "_now", return_value=2000000000))

    def tearDown(self):
        for guard in self.guards:
            guard.assert_not_called()

    def deny(self, call, reason=None):
        with self.assertRaises(AuthorityStateDenied) as caught:
            call()
        if reason:
            self.assertEqual(caught.exception.reason, reason)
        return caught.exception.reason

    def row(self, store, sql):
        with closing(sqlite3.connect(store.path)) as db:
            return db.execute(sql).fetchone()

    def enrollment(self):
        f = authority_tests.SyntheticFixture()
        e = enrollment_tests.Fixture()
        e.key = f.credential_key
        e.credential_id = _bytes(f.enrollment["credential_id"], 255)
        e.ceremony = replace(
            e.ceremony, rp_id=f.policy["rp_id"], origin=f.policy["origin"],
            assigned_human_id=f.enrollment["github_user_id"],
            user_handle=_bytes(f.enrollment["user_handle"], 64),
            issued_at=f.now, expires_at=f.now + 240,
        )
        self.clock.return_value = f.now
        store = CeremonyStateStore.create(self.root / (str(uuid4()) + ".db"))
        issued = store.prepare_enrollment(e.ceremony)
        self.assertEqual(
            json.loads(self.row(store, "SELECT record FROM enrollment_ceremonies")[0])["creation_nonce"],
            enrollment_tests._b64(issued.ceremony.creation_nonce),
        )
        self.assertNotEqual(issued.ceremony.creation_nonce, e.ceremony.creation_nonce)
        self.assertNotEqual(issued.ceremony.confirmation_nonce, e.ceremony.confirmation_nonce)
        self.assertNotEqual(issued.ceremony.creation_nonce, issued.ceremony.confirmation_nonce)
        e.ceremony = issued.ceremony
        creation = e.creation(
            rp=e.ceremony.rp_id,
            client=e.client("webauthn.create", issued.creation_challenge, e.ceremony.origin),
        )
        challenge = store.prepare_enrollment_confirmation(issued.ceremony_id, creation)
        self.assertEqual(self.row(store, "SELECT creation FROM enrollment_ceremonies")[0], creation)
        confirmation = e.confirmation(
            creation, rp=e.ceremony.rp_id, origin=e.ceremony.origin, challenge=challenge,
        )
        self.clock.return_value = f.now + 1
        proof = store.consume_enrollment(
            issued.ceremony_id, confirmation, now=f.now + 1, clock_uncertainty_seconds=0,
        )
        self.assertEqual(self.row(store, "SELECT count(*) FROM counters")[0], 0)
        f.enrollment = {
            **f.enrollment, "initial_sign_count": proof.verified_confirmation_sign_count,
            "operator_ceremony_digest": "sha256:" + hashlib.sha256(proof.to_json().encode()).hexdigest(),
            "created_at": f.now + 1,
        }
        return f, e, store, issued, proof

    def scope(self):
        f, e, store, enrollment, proof = self.enrollment()
        t = f.now
        f.scope = {**f.scope, "enrollment_digest": _hash(f.enrollment), "created_at": t + 2}
        policy_jws, enrollment_jws = f.signed("policy", f.policy), f.signed("enrollment", f.enrollment)
        self.clock.return_value = t + 2
        issued = store.prepare_scope(
            enrollment.ceremony_id, _canonical_bytes(f.scope),
            policy_jws=policy_jws, enrollment_jws=enrollment_jws,
            session_digest=authority_tests._digest("new-scope-session"), expires_at=t + 100,
        )
        self.assertEqual(self.row(store, "SELECT record FROM scope_challenges")[0], issued.challenge)
        f.scope_challenge = json.loads(issued.challenge)
        f.scope_evidence = {
            **f.scope_evidence, "scope_payload": f.scope,
            "challenge_record_digest": _hash(f.scope_challenge),
            "assertion": f.assertion(f.scope_challenge, 2),
            "enrollment_digest": _hash(f.enrollment), "verified_at": t + 3,
        }
        f.seal = {
            **f.seal, "scope_payload_digest": _hash(f.scope),
            "scope_evidence_digest": _hash(f.scope_evidence),
            "enrollment_digest": _hash(f.enrollment), "created_at": t + 4,
        }
        f.run = {
            **f.run, "scope_evidence_digest": _hash(f.scope_evidence),
            "dispatched_at": t + 5, "registered_at": t + 6,
        }
        f.observer = {
            **f.observer, "run_link_digest": _hash(f.run), "verified_at": t + 6,
        }
        f.consent = {
            **f.consent, "input_seal_digest": _hash(f.seal),
            "scope_evidence_digest": _hash(f.scope_evidence),
            "enrollment_digest": _hash(f.enrollment),
            "run_link": f.run, "run_link_digest": _hash(f.run), "created_at": t + 7,
        }
        bundle = ScopeVerificationBundle(
            policy_jws, enrollment_jws, f.signed("input_seal", f.seal),
            _canonical_bytes(f.scope_evidence), f.input_bytes,
        )
        context = replace(
            f.context(), now=t + 7, snapshot_created_at=t + 7, snapshot_expires_at=t + 12,
            prior_scope_sign_count=1, current_sign_count=1,
            enrollment_ceremony_digest=f.enrollment["operator_ceremony_digest"],
            oidc_issued_at=t + 6,
        )
        self.clock.return_value = context.now
        return f, store, issued, bundle, context

    def test_locally_minted_enrollment_is_consumed_as_candidate_not_active_counter(self):
        f, e, store, issued, proof = self.enrollment()
        self.assertEqual(proof.verified_confirmation_sign_count, 1)
        self.assertFalse(proof.execution_enabled)
        self.assertEqual(self.row(store, "SELECT count(*) FROM candidates")[0], 1)
        self.assertEqual(self.row(store, "SELECT count(*) FROM counters")[0], 0)
        self.deny(lambda: store.prepare_enrollment(e.ceremony), "state_replayed")
        self.deny(lambda: store.consume_enrollment(
            issued.ceremony_id, b"{}", now=f.now + 1, clock_uncertainty_seconds=0,
        ), "state_replayed")

    def test_exact_fresh_scope_and_historical_consent_share_one_counter_without_replay_clearing(self):
        f, store, issued, bundle, context = self.scope()
        receipt = store.consume_fresh_scope(issued.challenge_id, bundle, context)
        self.assertEqual((receipt.pre_count, receipt.post_count), (1, 2))
        self.assertFalse(receipt.execution_enabled)
        self.assertEqual(self.row(store, "SELECT sign_count FROM counters")[0], 2)
        self.assertEqual(self.row(store, "SELECT count(*) FROM scope_terminal_ids")[0], 3)
        current = replace(context, current_sign_count=2)
        prepared = store.prepare_execution(bundle, _canonical_bytes(f.consent), current, f.now + 45)
        f.execution_challenge = json.loads(prepared.challenge)
        f.authority = {
            **f.authority, "consent": f.consent, "consent_digest": _hash(f.consent),
            "assertion": f.assertion(f.execution_challenge, 3),
            "challenge_record_digest": _hash(f.execution_challenge),
            "scope_evidence_digest": _hash(f.scope_evidence),
            "enrollment_digest": _hash(f.enrollment),
            "observer_receipt_digest": _hash(f.observer), "confirmation_committed_at": f.now + 8,
        }
        current = replace(
            current, now=f.now + 9, snapshot_created_at=f.now + 9,
            snapshot_expires_at=f.now + 14, execution_challenge=prepared.challenge,
        )
        self.clock.return_value = current.now
        authority = AuthorityVerificationBundle(
            bundle, f.signed("authority", f.authority),
            f.signed("assurance", f.assurance), f.signed("observer", f.observer),
        )
        result = store.consume_execution(prepared.challenge_id, authority, current)
        self.assertEqual((result.state, result.sign_count), ("consumed", 3))
        self.assertFalse(result.execution_enabled)
        self.assertEqual(self.row(store, "SELECT count(*) FROM scope_terminal_ids")[0], 3)
        self.assertEqual(self.row(store, "SELECT count(*) FROM terminal_ids")[0], 7)
        self.deny(lambda: store.consume_fresh_scope(issued.challenge_id, bundle, context), "state_replayed")

    def test_stale_counter_unbound_nonce_wrong_signature_and_expiry_burn_scope_without_counter(self):
        for mutation in ("counter", "nonce", "signature", "expiry"):
            with self.subTest(mutation=mutation):
                f, store, issued, bundle, context = self.scope()
                if mutation == "counter":
                    context = replace(context, current_sign_count=2)
                elif mutation == "nonce":
                    context = replace(context, scope_challenge=_canonical_bytes({**f.scope_challenge, "session_digest": authority_tests._digest("wrong")}))
                elif mutation == "signature":
                    evidence = {**f.scope_evidence, "assertion": f.assertion(f.scope_challenge, 2, flags=1)}
                    bundle = replace(bundle, scope_evidence=_canonical_bytes(evidence))
                else:
                    context = replace(context, now=f.now + 100)
                    self.clock.return_value = context.now
                self.deny(lambda: store.consume_fresh_scope(issued.challenge_id, bundle, context))
                self.assertEqual(self.row(store, "SELECT state FROM scope_challenges")[0], "denied")
                self.assertEqual(self.row(store, "SELECT count(*) FROM counters")[0], 0)
                self.assertEqual(self.row(store, "SELECT count(*) FROM scopes")[0], 0)
                self.deny(lambda: store.consume_fresh_scope(issued.challenge_id, bundle, context), "state_replayed")

    def test_consent_requires_exact_durable_scope_and_cannot_bootstrap_historical_evidence(self):
        f, store, issued, bundle, context = self.scope()
        historical = replace(context, current_sign_count=2)
        self.deny(lambda: store.prepare_execution(bundle, _canonical_bytes(f.consent), historical, f.now + 45))
        self.assertEqual(self.row(store, "SELECT count(*) FROM counters")[0], 0)
        store.consume_fresh_scope(issued.challenge_id, bundle, context)
        altered = replace(bundle, scope_evidence=b" " + bundle.scope_evidence)
        self.deny(lambda: store.prepare_execution(altered, _canonical_bytes(f.consent), historical, f.now + 45), "state_binding_denied")
        self.assertEqual(self.row(store, "SELECT count(*) FROM challenges")[0], 0)

    def test_schema_versions_guard_replacement_and_uncertain_commit_never_migrate_or_recover(self):
        f, store, issued, bundle, context = self.scope()
        self.deny(lambda: AuthorityStateStore.open(store.path, store.store_id, store.file_identities))
        class FailedCommit(sqlite3.Connection):
            def commit(self):
                raise sqlite3.OperationalError("synthetic commit uncertainty")
        with patch.object(base, "_connect", side_effect=lambda p: sqlite3.connect(
            p.as_uri() + "?mode=rw", uri=True, isolation_level=None, factory=FailedCommit,
        )):
            self.deny(lambda: store.consume_fresh_scope(issued.challenge_id, bundle, context), "state_outcome_unknown")
        self.deny(lambda: CeremonyStateStore.open(store.path, store.store_id, store.file_identities), "state_quarantined")

    def test_invalid_confirmation_is_permanently_denied_without_candidate_or_counter(self):
        e = enrollment_tests.Fixture()
        e.ceremony = replace(e.ceremony, expires_at=2000000200)
        store = CeremonyStateStore.create(self.root / (str(uuid4()) + ".db"))
        issued = store.prepare_enrollment(e.ceremony)
        creation = e.creation(ceremony=issued.ceremony)
        store.prepare_enrollment_confirmation(issued.ceremony_id, creation)
        self.deny(lambda: store.consume_enrollment(
            issued.ceremony_id, b"{}", now=2000000000, clock_uncertainty_seconds=0,
        ), "state_crypto_denied")
        self.assertEqual(store.inspect_enrollment(issued.ceremony_id).state, "denied")
        self.assertEqual(self.row(store, "SELECT count(*) FROM candidates")[0], 0)
        self.assertEqual(self.row(store, "SELECT count(*) FROM counters")[0], 0)
        self.deny(lambda: store.consume_enrollment(
            issued.ceremony_id, b"{}", now=2000000000, clock_uncertainty_seconds=0,
        ), "state_replayed")

    def test_signed_initial_counter_claim_cannot_replace_candidate_signature_count(self):
        f, e, store, enrollment, proof = self.enrollment()
        f.enrollment = {**f.enrollment, "initial_sign_count": 2}
        f.scope = {**f.scope, "enrollment_digest": _hash(f.enrollment)}
        self.deny(lambda: store.prepare_scope(
            enrollment.ceremony_id, _canonical_bytes(f.scope),
            policy_jws=f.signed("policy", f.policy),
            enrollment_jws=f.signed("enrollment", f.enrollment),
            session_digest=authority_tests._digest("scope"), expires_at=f.now + 100,
        ), "state_counter_denied")
        self.assertEqual(self.row(store, "SELECT count(*) FROM scope_challenges")[0], 0)
        self.assertEqual(self.row(store, "SELECT initial_count FROM candidates")[0], 1)

    def test_two_processes_consume_one_fresh_scope_and_advance_one_counter(self):
        f, store, issued, bundle, context = self.scope()
        mp = multiprocessing.get_context("spawn")
        ready, output, start = mp.Queue(), mp.Queue(), mp.Event()
        children = [
            mp.Process(target=_scope_worker, args=(
                str(store.path), store.store_id, store.file_identities,
                issued.challenge_id, bundle, context, ready, start, output,
            )) for _ in range(2)
        ]
        for child in children:
            child.start()
        try:
            self.assertEqual([ready.get(timeout=45) for _ in children], ["ready", "ready"])
            start.set()
            results = [output.get(timeout=45) for _ in children]
            self.assertEqual(results.count(("consumed", 2)), 1)
            self.assertIn(next(result[0] for result in results if result[0] != "consumed"),
                          ("state_replayed", "state_quarantined"))
        finally:
            for child in children:
                child.join(timeout=45)
                if child.is_alive():
                    child.terminate()
                    child.join(timeout=10)
            ready.close()
            output.close()
        self.assertTrue(all(child.exitcode == 0 for child in children))
        self.assertEqual(store.inspect_scope(issued.challenge_id).state, "consumed")
        self.assertEqual(self.row(store, "SELECT sign_count FROM counters")[0], 2)
        self.assertEqual(self.row(store, "SELECT count(*) FROM scopes")[0], 1)


if __name__ == "__main__":
    unittest.main()
