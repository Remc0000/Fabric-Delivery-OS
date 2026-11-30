"""Fresh scope verification with real ephemeral WebAuthn/JWS keys; synthetic only."""

from __future__ import annotations

import copy
from dataclasses import replace
import hashlib
import json
from pathlib import Path
import socket
import sqlite3
import subprocess
import sys
import unittest
from unittest.mock import patch

from fabric_delivery_authority import (
    AuthorityDenied, verify_authority, verify_fresh_scope, verify_scope,
)
from fabric_delivery_authority._records import REASONS, _b64, _bytes, _canonical_bytes, _hash
from fabric_delivery_core.authorization import SQLiteAuthorizationStore
from fabric_delivery_core.registry_dispatch import SQLiteRegistryDispatchStore

from test_authority_verifier import HAS_CRYPTO, SyntheticFixture, _digest

if HAS_CRYPTO:
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.asymmetric import ec


LOCKED = 7
GREASE = ("other_keys_can_be_added_here", "do not compare clientDataJSON against a template. See https://goo.gl/yabPex")


def _reseal(f: SyntheticFixture) -> None:
    # Recompute digests that bind the (changed) scope evidence; the existing
    # fixture signs every JWS from these records at bundle construction time.
    f.scope_evidence["challenge_record_digest"] = _hash(f.scope_challenge)
    f.seal = {**f.seal, "scope_evidence_digest": _hash(f.scope_evidence)}
    f.run = {**f.run, "scope_evidence_digest": _hash(f.scope_evidence)}


def _fresh(f: SyntheticFixture, count: int = LOCKED + 1, *, start: int = -40, end: int = 60, **assertion) -> SyntheticFixture:
    f.scope_challenge = f.challenge(f.scope, "FDO/scope/v1", f.now + start, f.now + end)
    f.scope_evidence = {**f.scope_evidence, "assertion": f.assertion(f.scope_challenge, count, **assertion)}
    _reseal(f)
    return f


def _locked(f: SyntheticFixture, prior: int = LOCKED, current: int = LOCKED, **changes):
    return replace(f.context(), prior_scope_sign_count=prior, current_sign_count=current, **changes)


@unittest.skipUnless(HAS_CRYPTO, "authority extra unavailable; no cryptographic proof")
class FreshScopeTests(unittest.TestCase):
    def setUp(self):
        self.fixture = _fresh(SyntheticFixture())

    def deny(self, bundle=None, ctx=None, function=verify_fresh_scope):
        f = self.fixture
        with self.assertRaises(AuthorityDenied) as error:
            function(bundle or f.scope_bundle(), ctx or _locked(f))
        self.assertIn(error.exception.reason, REASONS)
        self.assertNotIn("synthetic-", str(error.exception))
        self.assertIsNone(error.exception.__cause__)
        return error.exception.reason

    def test_fresh_assertion_advances_beyond_locked_counter_read_only(self):
        f = self.fixture
        ctx = _locked(f)
        result = verify_fresh_scope(f.scope_bundle(), ctx)
        self.assertEqual((result.kind, result.new_sign_count), ("fresh_scope", LOCKED + 1))
        self.assertEqual(result.record_digest, _hash(f.seal))
        self.assertEqual(result.enrollment_digest, _hash(f.enrollment))
        self.assertEqual(result.input_digest, f.request["manifest"]["input_digest"])
        self.assertLessEqual(result.expires_at, f.scope_challenge["expires_at"])
        self.assertFalse(result.execution_enabled)
        self.assertTrue(result.requires_reverification)
        self.assertIsNone(result.decision)
        self.assertNotIn(f.input_bytes.decode(), result.to_json())
        self.assertEqual((ctx.prior_scope_sign_count, ctx.current_sign_count), (LOCKED, LOCKED))
        with self.assertRaises(AuthorityDenied):
            result.to_approval_binding()
        uncertain = _fresh(SyntheticFixture(), end=2)
        self.assertEqual(verify_fresh_scope(uncertain.scope_bundle(), _locked(uncertain)).expires_at, uncertain.now + 2)

    def test_no_network_model_grant_enqueue_or_database_calls(self):
        f = self.fixture
        bundle, ctx = f.scope_bundle(), _locked(f)
        self.assertEqual(verify_fresh_scope(bundle, ctx).new_sign_count, LOCKED + 1)
        with (
            patch.object(socket, "socket", side_effect=AssertionError("network forbidden")) as network,
            patch.object(sqlite3, "connect", side_effect=AssertionError("database forbidden")) as database,
            patch.object(SQLiteAuthorizationStore, "authorize", side_effect=AssertionError("grant forbidden")) as auth,
            patch.object(SQLiteRegistryDispatchStore, "enqueue", side_effect=AssertionError("enqueue forbidden")) as enqueue,
            patch("fabric_delivery_core.agent_runtime.run_agent_once", side_effect=AssertionError("model forbidden")) as model,
        ):
            self.assertEqual(verify_fresh_scope(bundle, ctx).new_sign_count, LOCKED + 1)
            self.deny(bundle, _locked(f, current=LOCKED + 1))
        for mock in (network, database, auth, enqueue, model):
            mock.assert_not_called()

    def test_counter_must_exceed_identical_locked_pre_counter(self):
        f = self.fixture
        bundle = f.scope_bundle()
        for prior, current in ((LOCKED - 1, LOCKED), (LOCKED, LOCKED + 1), (LOCKED + 1, LOCKED + 1)):
            with self.subTest(prior=prior, current=current):
                expected = "authority_counter_denied" if prior != current else "authority_webauthn_denied"
                self.assertEqual(self.deny(bundle, _locked(f, prior, current)), expected)
        for count, locked in ((LOCKED, LOCKED), (LOCKED - 1, LOCKED), (0, 0)):
            with self.subTest(count=count, locked=locked):
                g = _fresh(SyntheticFixture(), count)
                self.assertEqual(self.deny(g.scope_bundle(), _locked(g, locked, locked)), "authority_webauthn_denied")
        enrollment = {**f.enrollment, "initial_sign_count": LOCKED + 1}
        scope = replace(bundle, enrollment_jws=f.signed("enrollment", enrollment))
        ctx = _locked(f, current_enrollment_digest=_hash(enrollment))
        self.assertEqual(self.deny(scope, ctx), "authority_counter_denied")

    def test_historical_semantics_unchanged_and_cross_denied(self):
        historical = SyntheticFixture()
        old_bundle, old_ctx = historical.scope_bundle(), historical.context()
        self.assertEqual(verify_scope(old_bundle, old_ctx).new_sign_count, 1)
        self.assertEqual(verify_authority(historical.bundle(), old_ctx).new_sign_count, 2)
        self.assertEqual(self.deny(old_bundle, old_ctx), "authority_counter_denied")
        self.assertEqual(self.deny(old_bundle, replace(old_ctx, prior_scope_sign_count=1)), "authority_expired")
        f = self.fixture
        self.assertEqual(self.deny(f.scope_bundle(), _locked(f), verify_scope), "authority_counter_denied")
        expired = _fresh(SyntheticFixture(), start=-40, end=-20)
        self.assertEqual(verify_scope(expired.scope_bundle(), _locked(expired, current=LOCKED + 1)).new_sign_count, LOCKED + 1)
        self.assertEqual(self.deny(expired.scope_bundle(), _locked(expired)), "authority_expired")

    def test_signature_key_and_payload_drift(self):
        f = self.fixture
        bundle = f.scope_bundle()
        wrong = ec.generate_private_key(ec.SECP256R1())
        for field, kind, record in (
            ("policy_jws", "policy", f.policy), ("enrollment_jws", "enrollment", f.enrollment),
            ("input_seal_jws", "input_seal", f.seal),
        ):
            with self.subTest(jws=kind):
                self.assertEqual(self.deny(replace(bundle, **{field: f.signed(kind, record, private_key=wrong)})), "authority_signature_invalid")
        genuine, f.credential_key = f.credential_key, wrong
        g = copy.deepcopy(f.scope_evidence)
        g["assertion"] = f.assertion(f.scope_challenge, LOCKED + 1)
        f.credential_key = genuine
        seal = {**f.seal, "scope_evidence_digest": _hash(g)}
        run = {**f.run, "scope_evidence_digest": _hash(g)}
        forged = replace(bundle, scope_evidence=_canonical_bytes(g), input_seal_jws=f.signed("input_seal", seal))
        self.assertEqual(self.deny(forged, _locked(f, run_link=_canonical_bytes(run))), "authority_webauthn_denied")
        payload = copy.deepcopy(f.scope_evidence)
        payload["scope_payload"]["expires_at"] -= 1
        seal = {**f.seal, "scope_payload_digest": _hash(payload["scope_payload"]), "scope_evidence_digest": _hash(payload)}
        run = {**f.run, "scope_evidence_digest": _hash(payload)}
        drifted = replace(bundle, scope_evidence=_canonical_bytes(payload), input_seal_jws=f.signed("input_seal", seal))
        self.assertEqual(self.deny(drifted, _locked(f, run_link=_canonical_bytes(run))), "authority_binding_mismatch")
        self.assertEqual(self.deny(replace(bundle, input_bytes=f.input_bytes + b"\n")), "authority_binding_mismatch")

    def test_stored_challenge_nonce_session_and_replay(self):
        f = self.fixture
        bundle = f.scope_bundle()
        rebound = f.challenge(f.scope, "FDO/scope/v1", f.now - 40, f.now + 60)
        evidence = {**f.scope_evidence, "challenge_record_digest": _hash(rebound)}
        seal = {**f.seal, "scope_evidence_digest": _hash(evidence)}
        run = {**f.run, "scope_evidence_digest": _hash(evidence)}
        nonce_drift = replace(bundle, scope_evidence=_canonical_bytes(evidence), input_seal_jws=f.signed("input_seal", seal))
        ctx = _locked(f, scope_challenge=_canonical_bytes(rebound), run_link=_canonical_bytes(run))
        self.assertEqual(self.deny(nonce_drift, ctx), "authority_webauthn_denied")
        for field, value in (("session_digest", _digest("other-session")), ("domain", "FDO/consent/v1")):
            with self.subTest(stored_challenge=field):
                stored = {**f.scope_challenge, field: value}
                self.assertEqual(self.deny(bundle, _locked(f, scope_challenge=_canonical_bytes(stored))), "authority_binding_mismatch")
        for used in (
            f.scope_challenge["challenge_id"], _hash(f.scope_challenge), f.scope["upload_id"],
            f.scope_evidence["evidence_id"], f.seal["seal_id"],
        ):
            with self.subTest(replay="stored-unused-identifier"):
                self.assertEqual(self.deny(bundle, _locked(f, used_ids=frozenset({used}))), "authority_replayed")

    def test_root_epoch_reviewer_revision_and_run_context_drift(self):
        f = self.fixture
        bundle = f.scope_bundle()
        other_root = replace(f.pins[0], spki=SyntheticFixture().pins[0].spki)
        revised = copy.deepcopy(f.request)
        revised["issue"]["revision_digest"] = _digest("newer-revision")
        cases = (
            {"keys": (other_root,) + f.pins[1:]}, {"policy_epoch": 2}, {"enrollment_epoch": 2},
            {"current_enrollment_digest": _digest("revoked")}, {"native_reviewer_id": 999},
            {"registry_request": _canonical_bytes(revised)},
            {"run_link": _canonical_bytes({**f.run, "scope_evidence_digest": _digest("other-scope")})},
            {"run_link": _canonical_bytes({**f.run, "request_id": f.policy["policy_id"]})},
        )
        for changes in cases:
            with self.subTest(context=next(iter(changes))):
                expected = "authority_signature_invalid" if "keys" in changes else "authority_binding_mismatch"
                self.assertEqual(self.deny(bundle, _locked(f, **changes)), expected)
        self.assertEqual(self.deny(bundle, _locked(f, run_link=_canonical_bytes({**f.run, "dispatched_at": f.seal["created_at"] - 1}))), "authority_expired")

    def test_returned_expiry_capped_by_run_link_and_max_run_age(self):
        def cap(g, u=1):
            ctx = _locked(g, snapshot_created_at=g.now - 1, snapshot_expires_at=g.now + 4, clock_uncertainty_seconds=u)
            return ctx, min(g.run["expires_at"], g.run["dispatched_at"] + g.policy["native_max_run_age_seconds"]) - u

        def run_age(g, seconds):
            g.policy = {**g.policy, "native_max_run_age_seconds": seconds}
            g.scope = {**g.scope, "authority_policy_digest": _hash(g.policy)}
            g.scope_evidence = {**g.scope_evidence, "scope_payload": g.scope}
            g.seal = {**g.seal, "scope_payload_digest": _hash(g.scope), "authority_policy_digest": _hash(g.policy)}
            return _fresh(g)

        early = SyntheticFixture()
        early.run = {**early.run, "expires_at": early.now + 3}
        early = _fresh(early)
        aged = run_age(SyntheticFixture(), 28)
        self.assertEqual(aged.run["dispatched_at"] + 28, aged.now + 3)
        for name, g in (("run_link_expiry", early), ("max_run_age", aged)):
            with self.subTest(limit=name):
                ctx, limit = cap(g)
                result = verify_fresh_scope(g.scope_bundle(), ctx)
                self.assertLess(limit, g.scope_challenge["expires_at"] - 1)
                self.assertEqual((result.expires_at, limit), (g.now + 2, g.now + 2))
                self.assertLessEqual(result.expires_at, limit)
        stale = SyntheticFixture()
        stale.run = {**stale.run, "expires_at": stale.now}
        stale = _fresh(stale)
        for name, g in (("run_link_expiry", stale), ("max_run_age", run_age(SyntheticFixture(), 25))):
            with self.subTest(expired=name):
                self.assertEqual(self.deny(g.scope_bundle(), _locked(g)), "authority_expired")

    def test_time_uncertainty_and_authenticator_profile(self):
        g = _fresh(SyntheticFixture(), end=2)
        ctx = _locked(g, snapshot_created_at=g.now - 2, snapshot_expires_at=g.now + 3, clock_uncertainty_seconds=2)
        self.assertEqual(self.deny(g.scope_bundle(), ctx), "authority_expired")
        self.assertEqual(verify_fresh_scope(g.scope_bundle(), _locked(g)).new_sign_count, LOCKED + 1)
        for assertion, reason in (
            ({"origin": "https://wrong.example.invalid"}, "authority_webauthn_denied"),
            ({"rp": "wrong.example.invalid"}, "authority_webauthn_denied"),
            ({"flags": 1}, "authority_webauthn_denied"),
            ({"flags": 0x1D}, "authority_invalid_record"),
        ):
            with self.subTest(assertion=next(iter(assertion))):
                h = _fresh(SyntheticFixture(), **assertion)
                self.assertEqual(self.deny(h.scope_bundle(), _locked(h)), reason)

    def test_fresh_import_does_not_load_crypto_or_core_export(self):
        code = """
import sys
import fabric_delivery_core
from fabric_delivery_authority import verify_fresh_scope
for n in ('webauthn','jwt','cryptography','cbor2','requests','azure','agent_framework','openai','pyspark'):
    assert n not in sys.modules, n
assert not hasattr(fabric_delivery_core, 'verify_fresh_scope')
"""
        result = subprocess.run([sys.executable, "-B", "-c", code], cwd=Path(__file__).parents[1], capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr)


def _chromium_client(challenge: str, origin: str, **members) -> bytes:
    # Compact member order as emitted by Chromium, including its signed GREASE member.
    client = {"type": "webauthn.get", "challenge": challenge, "origin": origin, "crossOrigin": False, GREASE[0]: GREASE[1]}
    client.update(members)
    return json.dumps(client, separators=(",", ":")).encode()


def _resign(f: SyntheticFixture, assertion: dict, client: bytes) -> dict:
    # Genuine credential-key signature over the fixture's authenticator data and
    # these exact client bytes, so only clientDataJSON grammar is under test.
    auth = _bytes(assertion["authenticator_data"])
    signature = f.credential_key.sign(auth + hashlib.sha256(client).digest(), ec.ECDSA(hashes.SHA256()))
    return {**assertion, "client_data_json": _b64(client), "signature": _b64(signature)}


@unittest.skipUnless(HAS_CRYPTO, "authority extra unavailable; no cryptographic proof")
class ChromiumClientDataTests(unittest.TestCase):
    def build(self, name: str, flip=None, *, resign_replace=None, **members):
        fixture = _fresh(SyntheticFixture()) if name == "fresh_scope" else SyntheticFixture()
        challenge = (fixture.execution_challenge if name == "consent" else fixture.scope_challenge)["challenge_bytes"]
        client = _chromium_client(challenge, fixture.policy["origin"], **members)
        if resign_replace:
            client = client.replace(*resign_replace)
        signed = _resign(fixture, (fixture.authority if name == "consent" else fixture.scope_evidence)["assertion"], client)
        if flip:
            signed["client_data_json"] = _b64(client.replace(*flip))
        if name == "consent":
            fixture.authority = {**fixture.authority, "assertion": signed}
            return lambda: verify_authority(fixture.bundle(), fixture.context())
        fixture.scope_evidence = {**fixture.scope_evidence, "assertion": signed}
        _reseal(fixture)
        if name == "fresh_scope":
            return lambda: verify_fresh_scope(fixture.scope_bundle(), _locked(fixture))
        return lambda: verify_scope(fixture.scope_bundle(), fixture.context())

    def denied(self, operation) -> str:
        with self.assertRaises(AuthorityDenied) as error:
            operation()
        self.assertIsNone(error.exception.__cause__)
        return error.exception.reason

    def test_exact_chromium_grease_member_accepted_on_all_assertion_paths(self):
        for name, count in (("fresh_scope", LOCKED + 1), ("historical_scope", 1), ("consent", 2)):
            with self.subTest(path=name):
                self.assertEqual(self.build(name)().new_sign_count, count)

    def test_other_members_bad_values_and_unsigned_flips_still_denied(self):
        cases = (
            ({GREASE[0]: GREASE[1] + " "}, None, "authority_invalid_record"),
            ({GREASE[0]: GREASE[1].replace("yabPex", "yabPeX")}, None, "authority_invalid_record"),
            ({GREASE[0]: 1}, None, "authority_invalid_record"),
            ({"other_keys_can_be_added_here2": GREASE[1]}, None, "authority_invalid_record"),
            ({"topOrigin": "https://authority.example.invalid"}, None, "authority_invalid_record"),
            ({"crossOrigin": True}, None, "authority_invalid_record"),
            ({"tokenBinding": {"status": "present"}}, None, "authority_invalid_record"),
            ({}, (b'"crossOrigin":false', b'"crossOrigin": false'), "authority_webauthn_denied"),
        )
        for name in ("fresh_scope", "historical_scope", "consent"):
            for members, flip, reason in cases:
                with self.subTest(path=name, members=sorted(members), flip=bool(flip)):
                    self.assertEqual(self.denied(self.build(name, flip, **members)), reason)
        duplicate = (b'"crossOrigin":false,', b'"crossOrigin":false,"%s":"%s",' % (GREASE[0].encode(), GREASE[1].encode()))
        self.assertEqual(self.denied(self.build("fresh_scope", resign_replace=duplicate)), "authority_invalid_record")


if __name__ == "__main__":
    unittest.main()
