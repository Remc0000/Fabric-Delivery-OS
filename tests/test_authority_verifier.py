"""Synthetic in-memory keys/records only; never enrollment, grants or live state."""

from __future__ import annotations

from dataclasses import replace
import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import unittest
from unittest.mock import patch
from uuid import uuid4

from fabric_delivery_authority import (
    AuthorityContext, AuthorityDenied, AuthorityKeyPin, AuthorityVerificationBundle,
    ScopeVerificationBundle, parse_record, verify_authority, verify_enrollment,
    verify_policy, verify_scope,
)
from fabric_delivery_authority._records import _b64, _canonical_bytes, _hash
from fabric_delivery_core.authorization import SQLiteAuthorizationStore
from fabric_delivery_core.registry_dispatch import SQLiteRegistryDispatchStore


HAS_CRYPTO = all(importlib.util.find_spec(name) is not None for name in ("webauthn", "jwt", "cryptography", "cbor2"))
if HAS_CRYPTO:
    import cbor2
    import jwt
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import ec


def _id() -> str:
    return str(uuid4())


def _digest(label: str) -> str:
    return "sha256:" + hashlib.sha256(("synthetic-" + label).encode()).hexdigest()


class SyntheticFixture:
    """Actual signatures from ephemeral test keys; no executable issuer API."""

    def __init__(self) -> None:
        self.now = 2000000000
        t = self.now
        self.private_keys = {
            purpose: ec.generate_private_key(ec.SECP256R1())
            for purpose in ("policy_root", "enrollment_root", "observer_verification", "authority_issuer")
        }
        self.pins = tuple(
            AuthorityKeyPin(
                purpose, "synthetic-" + purpose, "synthetic-" + purpose, "synthetic-host",
                key.public_key().public_bytes(serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo),
            ) for purpose, key in self.private_keys.items()
        )
        self.credential_key = ec.generate_private_key(ec.SECP256R1())
        numbers = self.credential_key.public_key().public_numbers()
        cose = cbor2.dumps({1: 2, 3: -7, -1: 1, -2: numbers.x.to_bytes(32, "big"), -3: numbers.y.to_bytes(32, "big")}, canonical=True)
        self.input_bytes = b"Synthetic analysis proposal; no source records."
        self.acceptance = {name: _digest(name) for name in (
            "consent_semantics", "bypass_assurance", "enrollment_assurance", "software_scope",
        )}
        self.budget = {
            "authorization_digest": _digest("budget-reference"),
            "price_card_digest": _digest("price-reference"),
            "dispatch_profile_digest": _digest("profile"),
            "currency": "XXX", "max_reservation_units": 1, "expires_at": t + 250,
        }
        self.request = {
            "manifest": {
                "schema_version": 1, "request_id": _id(), "installation_id": "synthetic-installation",
                "solution_id": "synthetic-solution", "action": "analyze",
                "input_digest": "sha256:" + hashlib.sha256(self.input_bytes).hexdigest(),
                "artifact_digest": None, "environment": None,
                "target_baseline_digest": _digest("baseline"), "policy_digest": _digest("admission"),
                "execution_profile_digest": self.budget["dispatch_profile_digest"],
                "framework_digest": _digest("framework"), "control_workflow_digest": _digest("workflow"),
                "tool_snapshot_digest": _digest("tools"), "skill_snapshot_digest": _digest("skills"),
                "permitted_effects": ["model:invoke", "private:result"],
                "created_at": t - 200, "expires_at": t + 300,
            },
            "issue": {"repository_id": 101, "issue_number": 1, "repository_private": True, "revision_digest": _digest("issue")},
        }
        self.policy = {
            "schema_version": 1, "policy_id": _id(), "epoch": 1,
            "installation_id": "synthetic-installation", "solution_id": "synthetic-solution",
            "issuer_id": "synthetic-authority_issuer", "importer_audience": "synthetic-host",
            "rp_id": "authority.example.invalid", "origin": "https://authority.example.invalid",
            "accepted_route": "native_and_independent_private_confirmation",
            "acceptance_refs": self.acceptance,
            "assurance_versions": {
                "consent": "native_and_independent_private_confirmation_v1",
                "bypass": "operator_configuration_review_not_platform_attestation_v1",
                "enrollment": "operator_witnessed_dedicated_key_v1",
            },
            "admission_policy_digest": self.request["manifest"]["policy_digest"],
            "separation_policy_digest": _digest("separation"),
            "native_policy_digest": _digest("native-policy"), "oidc_policy_digest": _digest("oidc-policy"),
            "native_max_run_age_seconds": 180, "oidc_max_token_age_seconds": 120,
            "budget": self.budget,
            "public_key_pins": [
                {"purpose": p.purpose, "key_version": p.key_version, "spki_digest": p.spki_digest}
                for p in self.pins
            ],
            "transport_pins": [
                {"service_id": "synthetic-" + p, "purpose": p, "audience": "synthetic-host", "spki_digest": _digest(p)}
                for p in ("scope_transfer", "observation_transfer", "authority_transfer")
            ],
            "challenge_lifetime_seconds": 120, "import_lifetime_seconds": 60,
            "max_input_bytes": 65536, "max_clock_uncertainty_seconds": 5,
            "bypass_review_window_seconds": 600, "valid_from": t - 1000, "expires_at": t + 600,
        }
        self.enrollment = {
            "schema_version": 1, "enrollment_id": _id(), "epoch": 1,
            "installation_id": "synthetic-installation", "solution_id": "synthetic-solution",
            "github_user_id": 201, "credential_id": _b64(b"synthetic-credential"),
            "credential_public_key_cose": _b64(cose), "user_handle": _b64(b"synthetic-user"),
            "rp_id": self.policy["rp_id"], "origin": self.policy["origin"],
            "roles": ["scope_author", "execution_approver"],
            "credential_assurance": "operator_witnessed_dedicated_key",
            "attestation_evidence_digest": None, "operator_ceremony_digest": _digest("enrollment-ceremony"),
            "root_key_version": "synthetic-enrollment_root", "created_at": t - 900,
            "expires_at": t + 500, "initial_sign_count": 0,
        }
        self.scope = {
            "schema_version": 1, "scope_id": _id(), "upload_id": _id(),
            "registry_request": self.request, "registry_digest": _hash(self.request),
            "input_digest": self.request["manifest"]["input_digest"], "input_byte_count": len(self.input_bytes),
            "enrollment_digest": _hash(self.enrollment), "enrollment_epoch": 1, "github_user_id": 201,
            "authority_policy_digest": _hash(self.policy), "separation_policy_digest": _digest("separation"),
            "budget": self.budget, "acceptance_refs": self.acceptance,
            "created_at": t - 100, "expires_at": t + 200, "decision": "accept_scope",
        }
        self.scope_challenge = self.challenge(self.scope, "FDO/scope/v1", t - 40, t - 20)
        self.scope_evidence = {
            "schema_version": 1, "evidence_id": _id(), "scope_payload": self.scope,
            "challenge_record_digest": _hash(self.scope_challenge),
            "assertion": self.assertion(self.scope_challenge, 1),
            "enrollment_digest": _hash(self.enrollment), "verified_at": t - 30, "expires_at": t + 180,
        }
        self.seal = {
            "schema_version": 1, "seal_id": _id(), "issuer_id": self.policy["issuer_id"],
            "audience": "synthetic-host", "request_id": self.request["manifest"]["request_id"],
            "installation_id": "synthetic-installation", "solution_id": "synthetic-solution",
            "scope_payload_digest": _hash(self.scope), "scope_evidence_digest": _hash(self.scope_evidence),
            "registry_digest": _hash(self.request), "input_digest": self.scope["input_digest"],
            "input_byte_count": len(self.input_bytes), "media_type": "text/plain; charset=utf-8",
            "storage_object_id": _id(), "enrollment_digest": _hash(self.enrollment),
            "authority_policy_digest": _hash(self.policy), "created_at": t - 29, "expires_at": t + 150,
        }
        self.run = {
            "schema_version": 1, "dispatch_id": _id(), "request_id": self.request["manifest"]["request_id"],
            "manifest_digest": _hash(self.request["manifest"]), "registry_digest": _hash(self.request),
            "scope_evidence_digest": _hash(self.scope_evidence), "repository_id": 301,
            "repository_owner_id": "401", "workflow_id": 501,
            "workflow_path": ".github/workflows/synthetic.yml", "workflow_commit": "a" * 40,
            "workflow_digest": self.request["manifest"]["control_workflow_digest"],
            "trusted_ref": "refs/heads/synthetic", "run_id": 601, "run_attempt": 1,
            "gate_environment": "synthetic-gate", "environment_id": 701,
            "native_policy_digest": self.policy["native_policy_digest"],
            "oidc_policy_digest": self.policy["oidc_policy_digest"],
            "dispatch_api_version": "2026-03-10", "dispatch_body_digest": _digest("dispatch-body"),
            "dispatch_response_digest": _digest("dispatch-response"), "dispatched_at": t - 25,
            "registered_at": t - 24, "expires_at": t + 120,
        }
        self.assurance = {
            "schema_version": 1, "assurance_id": _id(), "authority_policy_digest": _hash(self.policy),
            "acceptance_refs": self.acceptance, "repository_id": 301, "environment_id": 701,
            "workflow_digest": self.run["workflow_digest"], "reviewed_setting": "disallow_admin_bypass",
            "evidence_provenance": "authenticated_operator_configuration_review_not_platform_attestation",
            "operator_enrollment_digest": _digest("operator-enrollment"),
            "operator_assertion_evidence_digest": _digest("operator-assertion"),
            "reviewed_at": t - 60, "expires_at": t + 120,
        }
        self.observer = {
            "schema_version": 1, "receipt_id": _id(), "observer_id": "synthetic-observer_verification",
            "audience": "synthetic-host", "request_id": self.run["request_id"],
            "registry_digest": self.run["registry_digest"], "broker_registration_digest": _digest("broker-registration"),
            "joined_observation_digest": _digest("join"), "run_link_digest": _hash(self.run),
            "native_reviewer_id": 201, "native_policy_digest": self.policy["native_policy_digest"],
            "oidc_policy_digest": self.policy["oidc_policy_digest"],
            "native_evidence_digest": _digest("native-evidence"), "oidc_evidence_digest": _digest("oidc-evidence"),
            "token_digest": _digest("token"), "token_id_digest": _digest("jti"),
            "verifier_snapshot_digest": _digest("verifier-bytes"),
            "dependency_snapshot_digest": _digest("dependency-bytes"),
            "app_provenance_evidence_digest": _digest("app-provenance"),
            "verified_at": t - 5, "expires_at": t + 70,
        }
        self.consent = {
            "schema_version": 1, "decision_id": _id(), "decision": "approve",
            "request_id": self.run["request_id"], "registry_digest": self.run["registry_digest"],
            "manifest_digest": self.run["manifest_digest"], "input_seal_digest": _hash(self.seal),
            "scope_evidence_digest": _hash(self.scope_evidence), "enrollment_digest": _hash(self.enrollment),
            "enrollment_epoch": 1, "github_reviewer_id": 201, "authority_policy_digest": _hash(self.policy),
            "admission_policy_digest": self.policy["admission_policy_digest"],
            "separation_policy_digest": self.policy["separation_policy_digest"],
            "run_link": self.run, "run_link_digest": _hash(self.run),
            "broker_registration_digest": self.observer["broker_registration_digest"],
            "joined_observation_digest": self.observer["joined_observation_digest"],
            "budget": self.budget, "acceptance_refs": self.acceptance, "issuer_id": self.policy["issuer_id"],
            "audience": "synthetic-host", "created_at": t - 4, "expires_at": t + 50,
        }
        self.execution_challenge = self.challenge(self.consent, "FDO/consent/v1", t - 3, t + 45)
        self.authority = {
            "schema_version": 1, "authority_id": _id(), "consent": self.consent,
            "consent_digest": _hash(self.consent), "assertion": self.assertion(self.execution_challenge, 2),
            "challenge_record_digest": _hash(self.execution_challenge),
            "scope_evidence_digest": _hash(self.scope_evidence), "enrollment_digest": _hash(self.enrollment),
            "assurance_record_digest": _hash(self.assurance), "observer_receipt_digest": _hash(self.observer),
            "confirmation_committed_at": t - 2, "expires_at": t + 40,
        }

    def challenge(self, payload: dict, domain: str, start: int, end: int) -> dict:
        nonce = os.urandom(32)
        value = hashlib.sha256(domain.encode() + b"\0" + nonce + b"\0" + _canonical_bytes(payload)).digest()
        return {
            "schema_version": 1, "challenge_id": _id(), "domain": domain, "nonce": _b64(nonce),
            "challenge_bytes": _b64(value), "payload_digest": _hash(payload),
            "session_digest": _digest("session-" + domain), "enrollment_digest": _hash(self.enrollment),
            "created_at": start, "expires_at": end, "state": "created",
        }

    def assertion(self, challenge: dict, count: int, *, flags: int = 5, origin: str | None = None, rp: str | None = None) -> dict:
        # Deliberately noncanonical client JSON: signature verification MUST
        # retain these original bytes rather than serialize the parsed dict.
        client = json.dumps({
            "origin": origin or self.policy["origin"], "type": "webauthn.get",
            "challenge": challenge["challenge_bytes"], "crossOrigin": False,
        }, indent=1).encode()
        auth = hashlib.sha256((rp or self.policy["rp_id"]).encode()).digest() + bytes([flags]) + count.to_bytes(4, "big")
        signature = self.credential_key.sign(auth + hashlib.sha256(client).digest(), ec.ECDSA(hashes.SHA256()))
        return {
            "credential_id": self.enrollment["credential_id"], "client_data_json": _b64(client),
            "authenticator_data": _b64(auth), "signature": _b64(signature),
            "user_handle": self.enrollment["user_handle"], "client_extension_results": {},
        }

    def signed(self, kind: str, record: dict, *, issuer: str | None = None, audience: str | None = None, headers: dict | None = None, private_key=None, raw: bytes | None = None) -> str:
        from fabric_delivery_authority._verifier import _SIGNED
        purpose, typ = _SIGNED[kind]
        pin = next(p for p in self.pins if p.purpose == purpose)
        time_field = {
            "policy": "valid_from", "enrollment": "created_at", "input_seal": "created_at",
            "authority": "confirmation_committed_at", "assurance": "reviewed_at",
            "observer": "verified_at",
        }[kind]
        envelope = {
            "schema_version": 1, "kind": kind, "issuer": issuer or pin.issuer,
            "audience": audience or pin.audience, "created_at": record[time_field],
            "expires_at": record["expires_at"], "record": record,
        }
        return jwt.PyJWS().encode(
            raw or _canonical_bytes(envelope),
            key=private_key or self.private_keys[purpose], algorithm="ES256",
            headers=headers or {"alg": "ES256", "kid": pin.key_version, "typ": typ},
        )

    def context(self) -> AuthorityContext:
        return AuthorityContext(
            keys=self.pins, now=self.now, snapshot_created_at=self.now, snapshot_expires_at=self.now + 5,
            current_policy_digest=_hash(self.policy), policy_epoch=1,
            current_enrollment_digest=_hash(self.enrollment), enrollment_epoch=1,
            registry_request=_canonical_bytes(self.request), run_link=_canonical_bytes(self.run),
            budget_reference=_canonical_bytes(self.budget), acceptance_refs=_canonical_bytes(self.acceptance),
            scope_challenge=_canonical_bytes(self.scope_challenge), execution_challenge=_canonical_bytes(self.execution_challenge),
            prior_scope_sign_count=0, current_sign_count=1, native_reviewer_id=201,
            operator_enrollment_digest=_digest("operator-enrollment"),
            enrollment_ceremony_digest=_digest("enrollment-ceremony"),
            operator_assertion_evidence_digest=_digest("operator-assertion"),
            assurance_record_digest=_hash(self.assurance), observer_receipt_digest=_hash(self.observer),
            verifier_snapshot_digest=self.observer["verifier_snapshot_digest"],
            dependency_snapshot_digest=self.observer["dependency_snapshot_digest"],
            native_evidence_digest=self.observer["native_evidence_digest"],
            oidc_evidence_digest=self.observer["oidc_evidence_digest"],
            joined_observation_digest=self.observer["joined_observation_digest"],
            token_digest=self.observer["token_digest"], token_id_digest=self.observer["token_id_digest"],
            joined_observation_expires_at=self.now + 75, oidc_issued_at=self.now - 6,
            oidc_expires_at=self.now + 80, authority_not_after=self.now + 300,
            clock_uncertainty_seconds=0,
            used_ids=frozenset(),
        )

    def scope_bundle(self) -> ScopeVerificationBundle:
        return ScopeVerificationBundle(
            self.signed("policy", self.policy), self.signed("enrollment", self.enrollment),
            self.signed("input_seal", self.seal), _canonical_bytes(self.scope_evidence), self.input_bytes,
        )

    def bundle(self) -> AuthorityVerificationBundle:
        return AuthorityVerificationBundle(
            self.scope_bundle(), self.signed("authority", self.authority),
            self.signed("assurance", self.assurance), self.signed("observer", self.observer),
        )


class BoundaryTests(unittest.TestCase):
    def test_strict_json_boundary(self):
        valid = {
            "schema_version": 1, "challenge_id": _id(), "domain": "FDO/scope/v1",
            "nonce": _b64(bytes(32)), "challenge_bytes": _b64(bytes(32)),
            "payload_digest": _digest("payload"), "session_digest": _digest("session"),
            "enrollment_digest": _digest("enrollment"), "created_at": 1, "expires_at": 2, "state": "created",
        }
        record = parse_record("challenge", json.dumps(valid))
        self.assertEqual(record.canonical_bytes, _canonical_bytes(valid))
        cases = [
            _canonical_bytes({**valid, "schema_version": True}),
            _canonical_bytes({**valid, "created_at": 1.0}),
            _canonical_bytes({**valid, "verified": True}),
            _canonical_bytes({k: v for k, v in valid.items() if k != "nonce"}),
            b'{"schema_version":1,"schema_version":1}',
            b"\xef\xbb\xbf" + _canonical_bytes(valid),
            b'{"private":"\xff"}',
            b'{"v":NaN}', b"{" + b" " * 262144 + b"}",
            b'{"x":' + b"[" * 1500 + b"0" + b"]" * 1500 + b"}",
        ]
        for raw in cases:
            with self.subTest(raw_length=len(raw)), self.assertRaises(AuthorityDenied) as error:
                parse_record("challenge", raw)
            self.assertEqual(str(error.exception), "authority_invalid_record")

    def test_fresh_base_import_does_not_load_crypto_or_sdk(self):
        code = """
import sys
import fabric_delivery_core
assert 'fabric_delivery_authority' not in sys.modules
import fabric_delivery_authority
for n in ('webauthn','jwt','cryptography','requests','azure','agent_framework','openai','pyspark'):
    assert n not in sys.modules, n
assert not hasattr(fabric_delivery_core, 'verify_authority')
"""
        result = subprocess.run([sys.executable, "-B", "-c", code], cwd=Path(__file__).parents[1], capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr)


@unittest.skipUnless(HAS_CRYPTO, "authority extra unavailable; no cryptographic proof")
class VerifierTests(unittest.TestCase):
    def setUp(self):
        self.fixture = SyntheticFixture()

    def deny(self, bundle=None, ctx=None):
        f = self.fixture
        with self.assertRaises(AuthorityDenied) as error:
            verify_authority(bundle or f.bundle(), ctx or f.context())
        self.assertNotIn("synthetic-", str(error.exception))
        self.assertIsNone(error.exception.__cause__)
        return error.exception.reason

    def test_complete_actual_signature_chain_returns_no_execution_authority(self):
        f = self.fixture
        result = verify_authority(f.bundle(), f.context())
        self.assertEqual(result.new_sign_count, 2)
        self.assertEqual(result.record_digest, _hash(f.authority))
        self.assertFalse(result.execution_enabled)
        self.assertTrue(result.requires_reverification)
        self.assertIn("durable_replay_burn_not_implemented", result.execution_blockers)
        self.assertNotIn("signature", result.to_json())
        self.assertNotIn(f.input_bytes.decode(), result.to_json())
        with self.assertRaises(AuthorityDenied):
            result.to_approval_binding()

    def test_independent_policy_enrollment_and_completed_scope_verification(self):
        f = self.fixture
        self.assertEqual(verify_policy(f.signed("policy", f.policy), f.context()).kind, "policy")
        self.assertEqual(verify_enrollment(f.signed("policy", f.policy), f.signed("enrollment", f.enrollment), f.context()).kind, "enrollment")
        self.assertEqual(verify_scope(f.scope_bundle(), f.context()).new_sign_count, 1)
        self.assertLess(f.scope_challenge["expires_at"], f.now)
        self.assertFalse(verify_scope(f.scope_bundle(), f.context()).execution_enabled)

    def test_same_read_only_snapshot_is_not_a_durable_burn(self):
        f = self.fixture
        bundle, ctx = f.bundle(), f.context()
        self.assertEqual(verify_authority(bundle, ctx).record_digest, verify_authority(bundle, ctx).record_digest)
        self.assertEqual(ctx.current_sign_count, 1)
        self.deny(bundle, replace(ctx, current_sign_count=2))
        for replay in (f.execution_challenge["challenge_id"], f.consent["decision_id"], f.authority["authority_id"], f.run["request_id"], ctx.token_id_digest):
            with self.subTest(replay_kind="bound-unused-state"):
                self.assertEqual(self.deny(bundle, replace(ctx, used_ids=frozenset({replay}))), "authority_replayed")
        for revoked in (
            _hash(f.policy), _hash(f.enrollment), _hash(f.seal), _hash(f.scope_evidence),
            ctx.keys[0].spki_digest,
        ):
            with self.subTest(revoked_record="root-policy-enrollment-or-input"):
                self.assertEqual(self.deny(bundle, replace(ctx, used_ids=frozenset({revoked}))), "authority_replayed")

    def test_no_network_or_grant_operations_even_on_valid_signatures(self):
        f = self.fixture
        bundle, ctx = f.bundle(), f.context()
        # Prime library/class imports, not a transport or grant. This also makes
        # the test independently runnable despite SSL's socket-class definition.
        self.assertFalse(verify_authority(bundle, ctx).execution_enabled)
        with (
            patch.object(socket, "socket", side_effect=AssertionError("network forbidden")) as network,
            patch.object(SQLiteAuthorizationStore, "authorize", side_effect=AssertionError("grant forbidden")) as auth,
            patch.object(SQLiteAuthorizationStore, "freeze", side_effect=AssertionError("freeze forbidden")) as freeze,
            patch.object(SQLiteRegistryDispatchStore, "enqueue", side_effect=AssertionError("enqueue forbidden")) as enqueue,
            patch("fabric_delivery_core.agent_runtime.run_agent_once", side_effect=AssertionError("model forbidden")) as model,
        ):
            self.assertFalse(verify_authority(bundle, ctx).execution_enabled)
            network.assert_not_called()
            auth.assert_not_called()
            freeze.assert_not_called()
            enqueue.assert_not_called()
            model.assert_not_called()

    def test_root_policy_and_enrollment_signatures_cannot_be_substituted(self):
        f = self.fixture
        bundle = f.bundle()
        wrong = ec.generate_private_key(ec.SECP256R1())
        for field, kind, record in (
            ("policy_jws", "policy", f.policy), ("enrollment_jws", "enrollment", f.enrollment),
            ("input_seal_jws", "input_seal", f.seal),
        ):
            with self.subTest(kind=kind):
                scope = replace(bundle.scope, **{field: f.signed(kind, record, private_key=wrong)})
                self.assertEqual(self.deny(replace(bundle, scope=scope)), "authority_signature_invalid")

    def test_jws_issuer_audience_headers_algorithms_and_signed_bytes(self):
        f = self.fixture
        bundle = f.bundle()
        for token in (
            f.signed("authority", f.authority, issuer="wrong-issuer"),
            f.signed("authority", f.authority, audience="wrong-audience"),
            f.signed("authority", f.authority, headers={"alg": "ES256", "kid": "wrong-key", "typ": "fdo-native-authority+jws"}),
            f.signed("authority", f.authority, headers={"alg": "ES256", "kid": "synthetic-authority_issuer", "typ": "fdo-native-authority+jws", "jku": "https://example.invalid/key"}),
            jwt.encode({"irrelevant": True}, "synthetic-secret-never-used-for-authority-0123456789", algorithm="HS256"),
            "e30.e30.AA",
        ):
            with self.subTest(case="signature-purpose-pin"):
                self.deny(replace(bundle, authority_jws=token))
        token = bundle.authority_jws
        parts = token.split(".")
        parts[1] = _b64(_canonical_bytes({"other": "signed bytes changed"}))
        self.assertEqual(self.deny(replace(bundle, authority_jws=".".join(parts))), "authority_signature_invalid")

    def test_duplicate_noncanonical_or_oversized_signed_json_denies(self):
        f = self.fixture
        bundle = f.bundle()
        good = {
            "schema_version": 1, "kind": "authority", "issuer": "synthetic-authority_issuer",
            "audience": "synthetic-host", "created_at": f.now - 2,
            "expires_at": f.authority["expires_at"], "record": f.authority,
        }
        duplicate = _canonical_bytes(good).replace(b'"schema_version":1', b'"schema_version":1,"schema_version":1', 1)
        for raw in (duplicate, json.dumps(good, indent=1).encode(), b'{"x":' + b" " * 196609 + b"}"):
            with self.subTest(length=len(raw)):
                token = f.signed("authority", f.authority, raw=raw)
                self.deny(replace(bundle, authority_jws=token))

    def test_unbound_cryptographically_signed_consent_denies(self):
        f = self.fixture
        bundle = f.bundle()
        mutations = {
            "request_id": _id(), "manifest_digest": _digest("wrong-manifest"),
            "registry_digest": _digest("wrong-registry"), "input_seal_digest": _digest("wrong-seal"),
            "scope_evidence_digest": _digest("wrong-scope"), "enrollment_epoch": 2,
            "github_reviewer_id": 999, "authority_policy_digest": _digest("wrong-policy"),
            "admission_policy_digest": _digest("wrong-admission"),
            "separation_policy_digest": _digest("wrong-separation"),
            "joined_observation_digest": _digest("wrong-join"),
            "broker_registration_digest": _digest("wrong-broker"),
            "issuer_id": "wrong-issuer", "audience": "wrong-audience",
        }
        for field, value in mutations.items():
            with self.subTest(field=field):
                authority = copy.deepcopy(f.authority)
                authority["consent"][field] = value
                authority["consent_digest"] = _hash(authority["consent"])
                self.deny(replace(bundle, authority_jws=f.signed("authority", authority)))
        for field, value in (("gate_environment", "other-gate"), ("run_id", 999), ("environment_id", 999), ("workflow_commit", "b" * 40), ("run_attempt", 2)):
            with self.subTest(run_field=field):
                authority = copy.deepcopy(f.authority)
                authority["consent"]["run_link"][field] = value
                authority["consent"]["run_link_digest"] = _hash(authority["consent"]["run_link"])
                authority["consent_digest"] = _hash(authority["consent"])
                self.deny(replace(bundle, authority_jws=f.signed("authority", authority)))

    def test_budget_and_assurance_versions_are_bound_not_booleans(self):
        f = self.fixture
        bundle = f.bundle()
        authority = copy.deepcopy(f.authority)
        authority["consent"]["budget"]["max_reservation_units"] = 2
        authority["consent_digest"] = _hash(authority["consent"])
        self.deny(replace(bundle, authority_jws=f.signed("authority", authority)))
        for field in ("assurance_versions", "acceptance_refs"):
            policy = copy.deepcopy(f.policy)
            del policy[field]
            scope = replace(bundle.scope, policy_jws=f.signed("policy", policy))
            self.deny(replace(bundle, scope=scope), replace(f.context(), current_policy_digest=_hash(policy)))
        self.deny(bundle, replace(f.context(), acceptance_refs=_canonical_bytes({**f.acceptance, "verified": True})))

    def test_missing_roles_custody_statement_or_root_ceremony_denies(self):
        f = self.fixture
        bundle = f.bundle()
        for field, value in (
            ("roles", ["scope_author"]), ("operator_ceremony_digest", _digest("wrong-ceremony")),
            ("credential_assurance", "User"), ("attestation_evidence_digest", _digest("invented-attestation")),
        ):
            with self.subTest(field=field):
                enrollment = copy.deepcopy(f.enrollment)
                enrollment[field] = value
                scope = replace(bundle.scope, enrollment_jws=f.signed("enrollment", enrollment))
                self.deny(replace(bundle, scope=scope), replace(f.context(), current_enrollment_digest=_hash(enrollment)))

    def test_current_context_epoch_revocation_pins_and_expiry(self):
        f = self.fixture
        bundle, ctx = f.bundle(), f.context()
        for changes in (
            {"policy_epoch": 2}, {"enrollment_epoch": 2},
            {"current_policy_digest": _digest("not-current")},
            {"current_enrollment_digest": _digest("not-current")},
            {"snapshot_expires_at": f.now}, {"snapshot_created_at": f.now + 1},
            {"now": f.now + 100, "snapshot_created_at": f.now + 100, "snapshot_expires_at": f.now + 105},
            {"native_reviewer_id": 999}, {"keys": tuple()},
            {"clock_uncertainty_seconds": 6},
        ):
            with self.subTest(change=next(iter(changes))):
                self.deny(bundle, replace(ctx, **changes))
        self.deny(bundle, {"verified": True})

    def test_authenticator_signature_origin_rp_ownership_presence_and_counter(self):
        f = self.fixture
        bundle = f.bundle()
        assertions = [
            f.assertion(f.execution_challenge, 2, origin="https://wrong.example.invalid"),
            f.assertion(f.execution_challenge, 2, rp="wrong.example.invalid"),
            f.assertion(f.execution_challenge, 2, flags=1),
            f.assertion(f.execution_challenge, 2, flags=4),
            f.assertion(f.execution_challenge, 2, flags=0),
            f.assertion(f.execution_challenge, 2, flags=0x1D),
            f.assertion(f.execution_challenge, 1),
            f.assertion(f.execution_challenge, 0),
            {**f.authority["assertion"], "user_handle": _b64(b"wrong-user")},
            {**f.authority["assertion"], "credential_id": _b64(b"wrong-credential")},
            {**f.authority["assertion"], "user_handle": None},
            {**f.authority["assertion"], "signature": _b64(bytes(64))},
        ]
        for assertion in assertions:
            with self.subTest(case="signed-authenticator-or-owner"):
                authority = {**f.authority, "assertion": assertion}
                self.deny(replace(bundle, authority_jws=f.signed("authority", authority)))

    def test_original_client_bytes_not_reserialized_and_duplicates_cross_origin_denied(self):
        f = self.fixture
        bundle = f.bundle()
        from fabric_delivery_authority._records import _bytes
        old = _bytes(f.authority["assertion"]["client_data_json"])
        client = json.loads(old)
        raw_cases = [
            _canonical_bytes(client),
            old.replace(b'"crossOrigin": false', b'"crossOrigin": true'),
            old.replace(b'"type": "webauthn.get"', b'"type": "webauthn.get", "type": "webauthn.get"'),
            _canonical_bytes({**client, "type": "webauthn.create"}),
            _canonical_bytes({**client, "tokenBinding": {"status": "present"}}),
            _canonical_bytes({**client, "challenge": _b64(os.urandom(32))}),
        ]
        for raw in raw_cases:
            with self.subTest(raw_bytes=len(raw)):
                authority = copy.deepcopy(f.authority)
                authority["assertion"]["client_data_json"] = _b64(raw)
                self.deny(replace(bundle, authority_jws=f.signed("authority", authority)))

    def test_fixed_cbor_profile_denies_before_decoder(self):
        f = self.fixture
        bundle = f.bundle()
        from fabric_delivery_authority._records import _bytes
        valid = _bytes(f.enrollment["credential_public_key_cose"])
        malformed = [b"\x9b" + b"\xff" * 8, b"\xbf" + valid[1:], valid + b"\0", valid[:2] + b"\x03" + valid[3:], b"\0" * 77, b"x" * 5000]
        for raw in malformed:
            with self.subTest(raw_bytes=len(raw)):
                enrollment = {**f.enrollment, "credential_public_key_cose": _b64(raw)}
                scope = replace(bundle.scope, enrollment_jws=f.signed("enrollment", enrollment))
                with patch("webauthn.helpers.decode_credential_public_key", side_effect=AssertionError("decoder must not see malformed CBOR")) as decoder:
                    self.deny(replace(bundle, scope=scope), replace(f.context(), current_enrollment_digest=_hash(enrollment)))
                    decoder.assert_not_called()

    def test_exact_input_bytes_and_scope_chain_binding(self):
        f = self.fixture
        bundle = f.bundle()
        for raw in (f.input_bytes + b"\n", b"\xff", b"\xef\xbb\xbf" + f.input_bytes, b"x" * 65537):
            with self.subTest(input_length=len(raw)):
                self.deny(replace(bundle, scope=replace(bundle.scope, input_bytes=raw)))
        scope = copy.deepcopy(f.scope_evidence)
        scope["scope_payload"]["github_user_id"] = 999
        seal = {**f.seal, "scope_payload_digest": _hash(scope["scope_payload"]), "scope_evidence_digest": _hash(scope)}
        altered = replace(bundle.scope, scope_evidence=_canonical_bytes(scope), input_seal_jws=f.signed("input_seal", seal))
        self.deny(replace(bundle, scope=altered))

    def test_challenge_domain_nonce_payload_session_and_freshness_binding(self):
        f = self.fixture
        bundle = f.bundle()
        for field, value in (
            ("domain", "FDO/scope/v1"), ("payload_digest", _digest("other-payload")),
            ("nonce", _b64(os.urandom(32))), ("challenge_bytes", _b64(os.urandom(32))),
            ("session_digest", _digest("other-session")), ("enrollment_digest", _digest("other-enrollment")),
            ("expires_at", f.now - 3), ("created_at", f.now + 1),
        ):
            with self.subTest(field=field):
                challenge = {**f.execution_challenge, field: value}
                self.deny(bundle, replace(f.context(), execution_challenge=_canonical_bytes(challenge)))
        authority = {**f.authority, "expires_at": f.now + 100}
        self.deny(replace(bundle, authority_jws=f.signed("authority", authority)))

    def test_operator_and_observer_receipts_require_signatures_and_exact_context(self):
        f = self.fixture
        bundle = f.bundle()
        for field in ("native_evidence_digest", "joined_observation_digest", "token_digest", "token_id_digest", "verifier_snapshot_digest", "dependency_snapshot_digest"):
            with self.subTest(field=field):
                self.deny(bundle, replace(f.context(), **{field: _digest("wrong-" + field)}))
        wrong = ec.generate_private_key(ec.SECP256R1())
        self.deny(replace(bundle, observer_jws=f.signed("observer", f.observer, private_key=wrong)))
        self.deny(replace(bundle, assurance_jws=f.signed("assurance", f.assurance, private_key=wrong)))
        self.deny(bundle, replace(f.context(), operator_assertion_evidence_digest=_digest("wrong-operator")))
        self.deny(bundle, replace(f.context(), assurance_record_digest=_digest("missing-assurance")))

    def test_missing_or_changed_dependency_pin_denies(self):
        f = self.fixture
        bundle = f.bundle()
        with patch("fabric_delivery_authority._verifier.version", return_value="unreviewed"):
            self.assertEqual(self.deny(bundle), "authority_dependency_unavailable")

    def test_rejection_is_verified_as_rejection_not_execution_permission(self):
        f = self.fixture
        bundle = f.bundle()
        consent = {**f.consent, "decision": "reject"}
        challenge = f.challenge(consent, "FDO/consent/v1", f.now - 3, f.now + 45)
        authority = {
            **f.authority, "consent": consent, "consent_digest": _hash(consent),
            "assertion": f.assertion(challenge, 2), "challenge_record_digest": _hash(challenge),
        }
        ctx = replace(f.context(), execution_challenge=_canonical_bytes(challenge))
        result = verify_authority(replace(bundle, authority_jws=f.signed("authority", authority)), ctx)
        self.assertEqual(result.decision, "reject")
        self.assertFalse(result.execution_enabled)
        self.assertLessEqual(result.expires_at, ctx.snapshot_expires_at)

    def test_native_oidc_join_and_absolute_ceiling_are_checked_independently(self):
        f = self.fixture
        bundle, ctx = f.bundle(), f.context()
        for changes in (
            {"joined_observation_expires_at": f.now},
            {"oidc_expires_at": f.now}, {"oidc_issued_at": f.now + 1},
            {"oidc_issued_at": f.now - 121}, {"authority_not_after": f.now},
            {"joined_observation_expires_at": f.now + 20},
            {"snapshot_created_at": f.now - 3, "snapshot_expires_at": f.now + 2, "clock_uncertainty_seconds": 2},
        ):
            with self.subTest(ceiling=next(iter(changes))):
                self.deny(bundle, replace(ctx, **changes))

    def test_signed_envelope_times_cannot_widen_or_relabel_record_times(self):
        f = self.fixture
        bundle = f.bundle()
        for created, expiry in (
            (f.now - 3, f.authority["expires_at"]),
            (f.authority["confirmation_committed_at"], f.authority["expires_at"] + 1),
        ):
            raw = _canonical_bytes({
                "schema_version": 1, "kind": "authority",
                "issuer": "synthetic-authority_issuer", "audience": "synthetic-host",
                "created_at": created, "expires_at": expiry, "record": f.authority,
            })
            self.assertEqual(
                self.deny(replace(bundle, authority_jws=f.signed("authority", f.authority, raw=raw))),
                "authority_binding_mismatch",
            )

    def test_credential_operator_and_transport_keys_cannot_cross_roles(self):
        f = self.fixture
        for roles in (
            ["scope_author", "execution_approver", "enrollment_operator"],
            ["scope_author", "execution_approver", "cancellation_operator"],
        ):
            enrollment = {**f.enrollment, "roles": roles}
            ctx = replace(f.context(), current_enrollment_digest=_hash(enrollment))
            with self.subTest(operator_roles=roles[-1]), self.assertRaises(AuthorityDenied) as denial:
                verify_enrollment(f.signed("policy", f.policy), f.signed("enrollment", enrollment), ctx)
            self.assertEqual(denial.exception.reason, "authority_assurance_missing")
        credential_spki = f.credential_key.public_key().public_bytes(
            serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo,
        )
        keys = tuple(replace(p, spki=credential_spki) if p.purpose == "authority_issuer" else p for p in f.pins)
        policy = {**f.policy, "public_key_pins": [
            {"purpose": p.purpose, "key_version": p.key_version, "spki_digest": p.spki_digest} for p in keys
        ]}
        ctx = replace(f.context(), keys=keys, current_policy_digest=_hash(policy))
        with self.assertRaises(AuthorityDenied) as denial:
            verify_enrollment(f.signed("policy", policy), f.signed("enrollment", f.enrollment), ctx)
        self.assertEqual(denial.exception.reason, "authority_pin_mismatch")
        policy = copy.deepcopy(f.policy)
        policy["transport_pins"][0]["spki_digest"] = f.pins[0].spki_digest
        with self.assertRaises(AuthorityDenied) as denial:
            verify_policy(f.signed("policy", policy), replace(f.context(), current_policy_digest=_hash(policy)))
        self.assertEqual(denial.exception.reason, "authority_pin_mismatch")


if __name__ == "__main__":
    unittest.main()
