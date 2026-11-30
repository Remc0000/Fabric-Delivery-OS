"""Focused tests for the optional read-only enrollment proof verifier.

Uses ephemeral in-memory P-256 keys and synthetic example.invalid responses;
no authenticator, browser, network, store or model is involved.
"""

from __future__ import annotations

from dataclasses import replace
import base64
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

from fabric_delivery_enrollment import (
    ENROLLMENT_PURPOSE, SUPPORTED_PROFILE, EnrollmentCeremony, EnrollmentDenied,
    confirmation_challenge, creation_challenge, verify_enrollment_proof,
)
from fabric_delivery_enrollment._ceremony import HARDWARE_ATTESTED_PROFILE, _b64


HAS_CRYPTO = all(importlib.util.find_spec(n) is not None for n in ("webauthn", "cryptography", "cbor2"))
if HAS_CRYPTO:
    import cbor2
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import ec

NOW = 1_900_000_000
RP = "example.invalid"
ORIGIN = "https://example.invalid"


def _dump(value: dict) -> bytes:
    return json.dumps(value, separators=(",", ":")).encode("utf-8")


class Fixture:
    def __init__(self) -> None:
        self.key = ec.generate_private_key(ec.SECP256R1())
        self.credential_id = os.urandom(32)
        self.ceremony = EnrollmentCeremony(
            profile=SUPPORTED_PROFILE, purpose=ENROLLMENT_PURPOSE, rp_id=RP, origin=ORIGIN,
            installation_id="synthetic-installation", solution_id="synthetic-solution",
            assignment_id="synthetic-assignment", assigned_human_id=1001,
            session_id="synthetic-session", user_handle=b"synthetic-user-handle",
            issued_at=NOW - 60, expires_at=NOW + 240,
            creation_nonce=os.urandom(32), confirmation_nonce=os.urandom(32),
        )

    @staticmethod
    def cose(key) -> bytes:
        n = key.public_key().public_numbers()
        return cbor2.dumps({1: 2, 3: -7, -1: 1, -2: n.x.to_bytes(32, "big"), -3: n.y.to_bytes(32, "big")}, canonical=True)

    @staticmethod
    def client(kind: str, challenge: bytes, origin: str = ORIGIN, **extra) -> bytes:
        return _dump({"type": kind, "challenge": _b64(challenge), "origin": origin, "crossOrigin": False, **extra})

    def creation(self, *, ceremony=None, key=None, flags=0x45, count=0, client=None,
                 attestation=None, cose=None, rp=RP, response_extra=None, top_extra=None) -> bytes:
        ceremony = ceremony or self.ceremony
        cid = self.credential_id
        auth = (
            hashlib.sha256(rp.encode()).digest() + bytes([flags]) + count.to_bytes(4, "big")
            + bytes(16) + len(cid).to_bytes(2, "big") + cid + (cose or self.cose(key or self.key))
        )
        if attestation is None:
            attestation = cbor2.dumps({"fmt": "none", "attStmt": {}, "authData": auth}, canonical=True)
        elif callable(attestation):
            attestation = attestation(auth)
        response = {
            "clientDataJSON": _b64(client or self.client("webauthn.create", creation_challenge(ceremony))),
            "attestationObject": _b64(attestation), **(response_extra or {}),
        }
        return _dump({
            "id": _b64(cid), "rawId": _b64(cid), "type": "public-key", "response": response,
            "clientExtensionResults": {}, **(top_extra or {}),
        })

    def confirmation(self, creation: bytes, *, ceremony=None, key=None, flags=0x05, count=1,
                     challenge=None, kind="webauthn.get", origin=ORIGIN, rp=RP,
                     user_handle=None, signature=None, client_extra=None) -> bytes:
        ceremony = ceremony or self.ceremony
        if challenge is None:
            challenge = confirmation_challenge(ceremony, creation)
        auth = hashlib.sha256(rp.encode()).digest() + bytes([flags]) + count.to_bytes(4, "big")
        client = self.client(kind, challenge, origin, **(client_extra or {}))
        if signature is None:
            signature = (key or self.key).sign(auth + hashlib.sha256(client).digest(), ec.ECDSA(hashes.SHA256()))
        cid = _b64(self.credential_id)
        return _dump({
            "id": cid, "rawId": cid, "type": "public-key",
            "response": {
                "clientDataJSON": _b64(client), "authenticatorData": _b64(auth),
                "signature": _b64(signature), "userHandle": _b64(user_handle or ceremony.user_handle),
            },
            "clientExtensionResults": {},
        })

    def verify(self, creation=None, confirmation=None, *, ceremony=None, now=NOW, uncertainty=30):
        creation = self.creation() if creation is None else creation
        if confirmation is None:
            confirmation = self.confirmation(creation, ceremony=ceremony)
        return verify_enrollment_proof(
            ceremony or self.ceremony, creation, confirmation, now=now, clock_uncertainty_seconds=uncertainty,
        )


class BoundaryTests(unittest.TestCase):
    def test_base_import_is_stdlib_only_and_not_wired_into_existing_packages(self):
        code = """
import sys
import fabric_delivery_core
assert 'fabric_delivery_enrollment' not in sys.modules
import fabric_delivery_enrollment as e
import fabric_delivery_ceremony_state
c = e.EnrollmentCeremony(e.SUPPORTED_PROFILE, e.ENROLLMENT_PURPOSE, 'example.invalid',
    'https://example.invalid', 'i', 's', 'a', 1, 'x', b'u', 0, 60, b'1' * 32, b'2' * 32)
assert len(e.creation_challenge(c)) == 32
for n in ('webauthn', 'cryptography', 'cbor2', 'jwt', 'requests', 'azure', 'agent_framework', 'openai', 'pyspark'):
    assert n not in sys.modules, n
assert not hasattr(fabric_delivery_core, 'verify_enrollment_proof')
"""
        src = Path(__file__).parents[1] / "src"
        env = {**os.environ, "PYTHONPATH": str(src)}
        result = subprocess.run([sys.executable, "-B", "-c", code], capture_output=True, text=True, timeout=60, env=env)
        self.assertEqual(result.returncode, 0, result.stderr)
        wired = [
            p.relative_to(src).as_posix() for p in src.rglob("*.py")
            if "fabric_delivery_enrollment" not in p.parts and "fabric_delivery_enrollment" in p.read_text(encoding="utf-8")
        ]
        self.assertEqual(wired, ["fabric_delivery_ceremony_state/_state.py"])


@unittest.skipUnless(HAS_CRYPTO, "authority extra unavailable; no cryptographic proof")
class EnrollmentVerifierTests(unittest.TestCase):
    def setUp(self):
        self.f = Fixture()

    def deny(self, creation=None, confirmation=None, **kwargs) -> str:
        with self.assertRaises(EnrollmentDenied) as error:
            self.f.verify(creation, confirmation, **kwargs)
        self.assertIsNone(error.exception.__cause__)
        self.assertNotIn("synthetic", str(error.exception))
        return error.exception.reason

    def test_actual_signed_confirmation_returns_bounded_read_only_evidence(self):
        from fabric_delivery_core.authorization import SQLiteAuthorizationStore
        from fabric_delivery_core.registry_dispatch import SQLiteRegistryDispatchStore

        f = self.f
        creation = f.creation(count=5)
        confirmation = f.confirmation(creation, count=6)
        self.assertEqual(f.verify(creation, confirmation).verified_confirmation_sign_count, 6)
        with (
            patch.object(socket, "socket", side_effect=AssertionError("network forbidden")) as network,
            patch.object(SQLiteAuthorizationStore, "authorize", side_effect=AssertionError("grant")) as auth,
            patch.object(SQLiteAuthorizationStore, "freeze", side_effect=AssertionError("freeze")) as freeze,
            patch.object(SQLiteRegistryDispatchStore, "enqueue", side_effect=AssertionError("enqueue")) as enqueue,
            patch("fabric_delivery_core.agent_runtime.run_agent_once", side_effect=AssertionError("model")) as model,
        ):
            evidence = f.verify(creation, confirmation)
            for mock in (network, auth, freeze, enqueue, model):
                mock.assert_not_called()
        spki = f.key.public_key().public_bytes(serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo)
        self.assertEqual(evidence.credential_public_key_spki_digest, "sha256:" + hashlib.sha256(spki).hexdigest())
        self.assertEqual(evidence.credential_public_key_cose, _b64(f.cose(f.key)))
        self.assertEqual(evidence.credential_id, _b64(f.credential_id))
        self.assertEqual((evidence.unattested_creation_sign_count, evidence.confirmation_counter_lower_bound), (5, 0))
        self.assertEqual(evidence.creation_response_digest, "sha256:" + hashlib.sha256(creation).hexdigest())
        self.assertFalse(evidence.execution_enabled)
        self.assertIn("hardware_model_key_custody_and_isolation_unknown", evidence.unknown)
        self.assertIn("creation_sign_count_untrusted_not_initial_counter", evidence.unknown)
        data = json.loads(evidence.to_json())
        self.assertEqual(evidence.to_json(), json.dumps(data, sort_keys=True, separators=(",", ":")))
        self.assertIs(data["execution_enabled"], False)
        self.assertIs(data["enrollment_statement"], False)
        self.assertEqual(data["attestation_format"], "none")
        text = evidence.to_json()
        for secret in (f.ceremony.creation_nonce, f.ceremony.confirmation_nonce):
            self.assertNotIn(_b64(secret), text)
        self.assertNotIn(json.loads(confirmation)["response"]["signature"], text)
        self.assertNotIn(json.loads(confirmation)["response"]["clientDataJSON"], text)
        self.assertNotIn("trusted", text.replace("untrusted", ""))

    def test_confirmation_is_bound_to_exact_creation_key_and_ceremony(self):
        f = self.f
        creation = f.creation()
        other_key = ec.generate_private_key(ec.SECP256R1())
        other_creation = f.creation(key=other_key)
        respaced = creation.replace(b'","rawId"', b'", "rawId"')
        cases = {
            "wrong_signing_key": (creation, f.confirmation(creation, key=other_key), "enrollment_confirmation_denied"),
            "other_creation_substituted": (creation, f.confirmation(other_creation, key=other_key), "enrollment_binding_mismatch"),
            "same_creation_reserialized": (respaced, f.confirmation(creation), "enrollment_binding_mismatch"),
            "creation_domain_challenge": (creation, f.confirmation(creation, challenge=creation_challenge(f.ceremony)), "enrollment_binding_mismatch"),
            "create_type_as_confirmation": (creation, f.confirmation(creation, kind="webauthn.create"), "enrollment_binding_mismatch"),
            "wrong_user_handle": (creation, f.confirmation(creation, user_handle=b"other-handle"), "enrollment_binding_mismatch"),
            "corrupt_signature": (creation, f.confirmation(creation, signature=b"\x30" + bytes(70)), "enrollment_confirmation_denied"),
        }
        for name, (c, a, reason) in cases.items():
            with self.subTest(name):
                self.assertEqual(self.deny(c, a), reason)
        for field, value in (
            ("session_id", "synthetic-session-2"), ("assignment_id", "synthetic-assignment-2"),
            ("assigned_human_id", 1002), ("user_handle", b"other-handle"),
            ("confirmation_nonce", os.urandom(32)), ("creation_nonce", os.urandom(32)),
        ):
            with self.subTest(changed=field):
                changed = replace(f.ceremony, **{field: value})
                self.assertEqual(self.deny(creation, f.confirmation(creation), ceremony=changed), "enrollment_binding_mismatch")

    def test_origin_rp_type_presence_verification_and_backup_flags(self):
        f = self.f
        creation = f.creation()
        cases = {
            "confirm_origin": (creation, f.confirmation(creation, origin="https://evil.example.invalid"), "enrollment_binding_mismatch"),
            "confirm_rp": (creation, f.confirmation(creation, rp="other.invalid"), "enrollment_binding_mismatch"),
            "confirm_up_only": (creation, f.confirmation(creation, flags=0x01), "enrollment_confirmation_denied"),
            "confirm_uv_only": (creation, f.confirmation(creation, flags=0x04), "enrollment_confirmation_denied"),
            "confirm_backed_up": (creation, f.confirmation(creation, flags=0x1D), "enrollment_confirmation_denied"),
            "create_origin": (f.creation(client=f.client("webauthn.create", creation_challenge(f.ceremony), "https://x.invalid")), None, "enrollment_binding_mismatch"),
            "create_type": (f.creation(client=f.client("webauthn.get", creation_challenge(f.ceremony))), None, "enrollment_binding_mismatch"),
            "create_cross_origin": (f.creation(client=_dump({"type": "webauthn.create", "challenge": _b64(creation_challenge(f.ceremony)), "origin": ORIGIN, "crossOrigin": True})), None, "enrollment_invalid_response"),
            "create_rp": (f.creation(rp="other.invalid"), None, "enrollment_binding_mismatch"),
            "create_no_uv": (f.creation(flags=0x41), None, "enrollment_creation_denied"),
            "create_backup_eligible": (f.creation(flags=0x4D), None, "enrollment_creation_denied"),
        }
        for name, (c, a, reason) in cases.items():
            with self.subTest(name):
                self.assertEqual(self.deny(c, a), reason)

    def test_chromium_client_data_grease_is_the_only_tolerated_extra_key(self):
        f = self.f
        grease = {"other_keys_can_be_added_here": "do not compare clientDataJSON against a template. See https://goo.gl/yabPex"}
        greased_creation = f.creation(client=f.client("webauthn.create", creation_challenge(f.ceremony), **grease))
        plain_creation = f.creation()
        for name, creation, extra in (
            ("both", greased_creation, grease), ("creation_only", greased_creation, None),
            ("confirmation_only", plain_creation, grease),
        ):
            with self.subTest(accepted=name):
                evidence = f.verify(creation, f.confirmation(creation, client_extra=extra))
                self.assertEqual(evidence.creation_response_digest, "sha256:" + hashlib.sha256(creation).hexdigest())

        def resplice(confirmation: bytes, old: bytes, new: bytes) -> bytes:
            # Edits signed client data without re-signing.
            value = json.loads(confirmation)
            encoded = value["response"]["clientDataJSON"]
            client = base64.urlsafe_b64decode(encoded + "=" * (-len(encoded) % 4))
            self.assertIn(old, client)
            value["response"]["clientDataJSON"] = _b64(client.replace(old, new))
            return _dump(value)

        greased = f.confirmation(greased_creation, client_extra=grease)
        key = "other_keys_can_be_added_here"
        cases = {
            "wrong_value": (greased_creation, f.confirmation(greased_creation, client_extra={key: "x"}), "enrollment_invalid_response"),
            "non_string_value": (greased_creation, f.confirmation(greased_creation, client_extra={key: False}), "enrollment_invalid_response"),
            "create_wrong_value": (f.creation(client=f.client("webauthn.create", creation_challenge(f.ceremony), **{key: grease[key] + " "})), None, "enrollment_invalid_response"),
            "unknown_key": (plain_creation, f.confirmation(plain_creation, client_extra={"other_keys_may_be_added_here": grease[key]}), "enrollment_invalid_response"),
            "top_origin": (plain_creation, f.confirmation(plain_creation, client_extra={**grease, "topOrigin": ORIGIN}), "enrollment_invalid_response"),
            "token_binding": (plain_creation, f.confirmation(plain_creation, client_extra={**grease, "tokenBinding": {"status": "present"}}), "enrollment_invalid_response"),
            "cross_origin_true": (plain_creation, f.confirmation(plain_creation, client_extra={**grease, "crossOrigin": True}), "enrollment_invalid_response"),
            "signed_bytes_respaced": (greased_creation, resplice(greased, b',"other_keys', b', "other_keys'), "enrollment_confirmation_denied"),
            "signed_grease_stripped": (greased_creation, resplice(greased, b',"' + key.encode() + b'":"' + grease[key].encode() + b'"', b""), "enrollment_confirmation_denied"),
            "creation_grease_stripped": (plain_creation, f.confirmation(greased_creation, client_extra=grease), "enrollment_binding_mismatch"),
        }
        for name, (c, a, reason) in cases.items():
            with self.subTest(name):
                self.assertEqual(self.deny(c, a), reason)

    def test_counter_policy_never_trusts_or_manufactures_counters(self):
        f = self.f
        for creation_count, confirm_count in ((0, 0), (7, 7), (7, 3)):
            with self.subTest(creation=creation_count, confirmation=confirm_count):
                creation = f.creation(count=creation_count)
                self.assertEqual(self.deny(creation, f.confirmation(creation, count=confirm_count)), "enrollment_counter_denied")
        creation = f.creation(count=0)
        evidence = f.verify(creation, f.confirmation(creation, count=1))
        self.assertEqual((evidence.unattested_creation_sign_count, evidence.verified_confirmation_sign_count), (0, 1))

    def test_unsupported_profiles_formats_and_algorithms_fail_closed(self):
        f = self.f
        creation = f.creation()
        hw = replace(f.ceremony, profile=HARDWARE_ATTESTED_PROFILE)
        self.assertEqual(self.deny(creation, f.confirmation(creation), ceremony=hw), "enrollment_profile_unsupported")
        packed = lambda auth: cbor2.dumps({"fmt": "packed", "attStmt": {"alg": -7, "sig": bytes(70)}, "authData": auth}, canonical=True)
        self.assertEqual(self.deny(f.creation(attestation=packed)), "enrollment_profile_unsupported")
        stmt = lambda auth: cbor2.dumps({"fmt": "none", "attStmt": {"x": 1}, "authData": auth}, canonical=True)
        self.assertEqual(self.deny(f.creation(attestation=stmt)), "enrollment_invalid_response")
        n = f.key.public_key().public_numbers()
        for name, cose in (
            ("es384_alg", cbor2.dumps({1: 2, 3: -35, -1: 1, -2: n.x.to_bytes(32, "big"), -3: n.y.to_bytes(32, "big")}, canonical=True)),
            ("eddsa", cbor2.dumps({1: 1, 3: -8, -1: 6, -2: bytes(32)}, canonical=True)),
            ("off_curve_point", bytes.fromhex("a5010203262001215820") + bytes(32) + bytes.fromhex("225820") + bytes(31) + b"\x01"),
        ):
            with self.subTest(name):
                self.assertIn(self.deny(f.creation(cose=cose)), {"enrollment_invalid_response", "enrollment_creation_denied"})

    def test_ceremony_types_and_clock_window(self):
        f = self.f
        c = f.ceremony
        for name, kwargs, reason in (
            ("expired", {"now": c.expires_at}, "enrollment_expired"),
            ("expiry_within_uncertainty", {"now": c.expires_at - 30, "uncertainty": 30}, "enrollment_expired"),
            ("future_issue", {"now": c.issued_at - 31, "uncertainty": 30}, "enrollment_expired"),
            ("uncertainty_bound", {"uncertainty": 121}, "enrollment_invalid_ceremony"),
            ("bool_clock", {"now": True}, "enrollment_invalid_ceremony"),
            ("lifetime", {"ceremony": replace(c, expires_at=c.issued_at + 601)}, "enrollment_invalid_ceremony"),
            ("same_nonces", {"ceremony": replace(c, confirmation_nonce=c.creation_nonce)}, "enrollment_invalid_ceremony"),
            ("origin_port", {"ceremony": replace(c, origin=ORIGIN + ":443")}, "enrollment_invalid_ceremony"),
            ("http_origin", {"ceremony": replace(c, origin="http://example.invalid")}, "enrollment_invalid_ceremony"),
            ("bool_human", {"ceremony": replace(c, assigned_human_id=True)}, "enrollment_invalid_ceremony"),
            ("text_handle", {"ceremony": replace(c, user_handle="synthetic")}, "enrollment_invalid_ceremony"),
            ("purpose", {"ceremony": replace(c, purpose="fdo-other-purpose")}, "enrollment_invalid_ceremony"),
        ):
            with self.subTest(name):
                ceremony = kwargs.pop("ceremony", c)
                creation = f.creation() if ceremony is c else b"{}"
                confirmation = f.confirmation(creation) if ceremony is c else b"{}"
                self.assertEqual(self.deny(creation, confirmation, ceremony=ceremony, **kwargs), reason)

    def test_raw_json_base64_and_cbor_bounds(self):
        f = self.f
        good = f.creation()
        confirm = f.confirmation(good)
        cid = _b64(f.credential_id)
        last = cid[-1]
        noncanonical = cid[:-1] + ("B" if last == "A" else chr(ord(last) ^ 1))
        short_id, long_id = os.urandom(15), os.urandom(256)

        def creation_auth_mutation(mutate):
            def build(auth):
                return cbor2.dumps({"fmt": "none", "attStmt": {}, "authData": mutate(auth)}, canonical=True)
            return f.creation(attestation=build)

        creations = {
            "duplicate_key": good[:-1] + b',"type":"public-key"}',
            "bom": b"\xef\xbb\xbf" + good,
            "extra_top": f.creation(top_extra={"authenticatorAttachment": "cross-platform"}),
            "extra_response": f.creation(response_extra={"transports": ["usb"]}),
            "extension_results": good.replace(b'"clientExtensionResults":{}', b'"clientExtensionResults":{"credProps":{"rk":false}}'),
            "number": good.replace(b'"clientExtensionResults":{}', b'"clientExtensionResults":{},"n":1.5'),
            "nan": good.replace(b'"clientExtensionResults":{}', b'"clientExtensionResults":NaN'),
            "padded_b64": good.replace(cid.encode(), (cid + "==").encode()),
            "noncanonical_b64": good.replace(cid.encode(), noncanonical.encode()),
            "id_mismatch": good.replace(b'"id":"' + cid.encode(), b'"id":"' + _b64(os.urandom(32)).encode()),
            "oversized": good[:-1] + b',"pad":"' + b"a" * 8192 + b'"}',
            "text_not_bytes": good.decode(),
            "deep_nesting": b'{"id":' + b"[" * 3000 + b"]" * 3000 + b"}",
            "trailing_cbor": f.creation(attestation=lambda auth: cbor2.dumps({"fmt": "none", "attStmt": {}, "authData": auth}, canonical=True) + b"\x00"),
            "nonminimal_length": f.creation(attestation=lambda auth: bytes.fromhex("a363666d74646e6f6e656761747453746d74a0686175746844617461") + b"\x59" + len(auth).to_bytes(2, "big") + auth),
            "extension_flag": creation_auth_mutation(lambda a: a[:32] + bytes([0xC5]) + a[33:] + cbor2.dumps({"credProtect": 1})),
            "truncated_cose": f.creation(cose=f.cose(f.key)[:-1]),
            "extra_cose_entry": f.creation(cose=b"\xa6" + f.cose(f.key)[1:] + b"\x23\x00"),
        }
        for name, raw in creations.items():
            with self.subTest(creation=name):
                self.assertIn(self.deny(raw, confirm), {"enrollment_invalid_response", "enrollment_creation_denied"})
        for name, raw in {
            "short_credential_id": short_id, "long_credential_id": long_id,
        }.items():
            with self.subTest(creation=name):
                f.credential_id = raw
                self.assertEqual(self.deny(f.creation(), b"{}"), "enrollment_invalid_response")
        f2 = Fixture()
        good2 = f2.creation()
        confirm2 = f2.confirmation(good2)
        signature_73 = f2.confirmation(good2, signature=b"\x30" + bytes(72))
        confirmations = {
            "extra_response_key": confirm2.replace(b'"userHandle"', b'"attachment":"x","userHandle"'),
            "missing_user_handle": json.dumps({**json.loads(confirm2), "response": {k: v for k, v in json.loads(confirm2)["response"].items() if k != "userHandle"}}).encode(),
            "long_signature": signature_73,
            "auth_data_38": confirm2.replace(
                json.loads(confirm2)["response"]["authenticatorData"].encode(),
                _b64(hashlib.sha256(RP.encode()).digest() + b"\x05" + (1).to_bytes(4, "big") + b"\x00").encode(),
            ),
            "oversized": confirm2[:-1] + b',"pad":"' + b"a" * 4096 + b'"}',
        }
        for name, raw in confirmations.items():
            with self.subTest(confirmation=name):
                with self.assertRaises(EnrollmentDenied) as error:
                    verify_enrollment_proof(f2.ceremony, good2, raw, now=NOW, clock_uncertainty_seconds=30)
                self.assertEqual(error.exception.reason, "enrollment_invalid_response")


if __name__ == "__main__":
    unittest.main()
