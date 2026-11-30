"""Real RSA signatures over synthetic claims; never live users or API tokens."""

from dataclasses import replace
import base64
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch
from uuid import uuid4

import jwt
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa

from fabric_delivery_operator_access import (
    OperatorAccessDenied, OperatorAccessPolicy, OperatorSigningKey, verify_operator_access,
)


class OperatorAccessTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        cls.pin = OperatorSigningKey(
            "synthetic-key",
            cls.key.public_key().public_bytes(
                serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo,
            ),
        )

    def setUp(self):
        self.now = 2000000000
        self.policy = OperatorAccessPolicy(
            tenant_id=str(uuid4()), api_client_id=str(uuid4()), browser_client_id=str(uuid4()),
            allowed_object_ids=frozenset({str(uuid4())}), signing_keys=(self.pin,),
            purpose_scopes=("fdo.enroll", "fdo.scope", "fdo.confirm", "fdo.cancel"),
            snapshot_created_at=self.now - 10, snapshot_expires_at=self.now + 30,
            max_token_age_seconds=300, clock_uncertainty_seconds=1,
        )
        self.claims = {
            "ver": "2.0", "iss": f"https://login.microsoftonline.com/{self.policy.tenant_id}/v2.0",
            "aud": self.policy.api_client_id, "tid": self.policy.tenant_id,
            "oid": next(iter(self.policy.allowed_object_ids)), "azp": self.policy.browser_client_id,
            "sub": "synthetic-pairwise-subject", "scp": "fdo.enroll fdo.scope fdo.confirm fdo.cancel",
            "iat": self.now - 20, "nbf": self.now - 20, "exp": self.now + 200,
        }

    def token(self, claims=None, headers=None, key=None):
        return jwt.encode(
            self.claims if claims is None else claims, key or self.key, algorithm="RS256",
            headers=headers or {"kid": self.pin.kid, "typ": "JWT"},
        )

    def exact_header_token(self, header):
        encoded = [
            base64.urlsafe_b64encode(json.dumps(value, separators=(",", ":")).encode()).rstrip(b"=")
            for value in (header, self.claims)
        ]
        signed = b".".join(encoded)
        signature = self.key.sign(signed, padding.PKCS1v15(), hashes.SHA256())
        return (signed + b"." + base64.urlsafe_b64encode(signature).rstrip(b"=")).decode()

    def verify(self, token=None, policy=None, purpose="enrollment", now=None):
        with patch("socket.socket", side_effect=AssertionError("Network forbidden")) as socket:
            result = verify_operator_access(
                token or self.token(), policy or self.policy,
                purpose=purpose, now=self.now if now is None else now,
            )
            socket.assert_not_called()
            return result

    def deny(self, call, reason=None):
        with self.assertRaises(OperatorAccessDenied) as caught:
            call()
        if reason:
            self.assertEqual(caught.exception.reason, reason)
        self.assertEqual(str(caught.exception), caught.exception.reason)

    def test_real_signature_and_each_purpose_return_bound_non_authority_evidence(self):
        for purpose, scope in zip(
            ("enrollment", "scope", "execution_confirmation", "cancellation"),
            self.policy.purpose_scopes,
        ):
            evidence = self.verify(purpose=purpose)
            self.assertEqual(evidence.required_scope, scope)
            self.assertEqual(evidence.expires_at, self.policy.snapshot_expires_at - 1)
            self.assertFalse(evidence.execution_enabled)
            rendered = evidence.to_json()
            self.assertNotIn(self.claims["oid"], rendered)
            self.assertNotIn(self.claims["sub"], rendered)
            self.assertIn("github_identity_mapping", rendered)

    def test_other_tenant_audience_client_or_subject_and_display_identity_cannot_admit(self):
        for name in ("tid", "aud", "azp", "oid", "iss"):
            with self.subTest(name=name):
                claims = {**self.claims, name: str(uuid4()), "email": "synthetic@example.invalid"}
                self.deny(lambda: self.verify(self.token(claims)), "operator_claim_denied")
        self.deny(lambda: self.verify(self.token({**self.claims, "oid": []})), "operator_claim_denied")
        self.deny(lambda: self.verify(self.token({**self.claims, "aud": [self.policy.api_client_id]})), "operator_claim_denied")

    def test_app_id_v1_role_only_and_missing_scopes_are_not_delegated_operator_tokens(self):
        for mutation in (
            {"idtyp": "app"}, {"ver": "1.0"}, {"scp": "other.scope"},
            {"scp": ""}, {"scp": "fdo.enroll fdo.enroll"}, {"scp": True},
        ):
            self.deny(lambda: self.verify(self.token({**self.claims, **mutation})), "operator_claim_denied")
        claims = {key: value for key, value in self.claims.items() if key != "scp"}
        claims["roles"] = ["fdo.enroll"]
        self.deny(lambda: self.verify(self.token(claims)), "operator_claim_denied")
        self.deny(lambda: self.verify(purpose="administrator"), "operator_invalid_policy")

    def test_signature_and_key_resolver_headers_cannot_override_the_pin(self):
        other = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        self.deny(lambda: self.verify(self.token(key=other)), "operator_signature_denied")
        self.deny(lambda: self.verify(self.token(headers={"kid": "other", "typ": "JWT"})), "operator_pin_denied")
        for field in ("jku", "x5u", "crit", "b64"):
            self.deny(lambda: self.verify(self.exact_header_token({
                "alg": "RS256", "kid": self.pin.kid, "typ": "JWT", field: "https://example.invalid",
            })), "operator_pin_denied")
        bad = jwt.encode(self.claims, b"synthetic-secret" * 2, algorithm="HS256", headers={"kid": self.pin.kid})
        self.deny(lambda: self.verify(bad), "operator_pin_denied")
        header = {"kid": self.pin.kid, "typ": "JWT", "x5t": base64.urlsafe_b64encode(bytes(20)).rstrip(b"=").decode()}
        self.verify(self.token(headers=header))

    def test_windows_age_and_actual_int_types_are_closed_at_conservative_boundaries(self):
        for name in ("iat", "nbf"):
            self.deny(lambda: self.verify(self.token({**self.claims, name: self.now})), "operator_expired")
        self.deny(lambda: self.verify(self.token({**self.claims, "exp": self.now + 1})), "operator_expired")
        self.deny(lambda: self.verify(policy=replace(self.policy, max_token_age_seconds=20)), "operator_expired")
        self.deny(lambda: self.verify(policy=replace(self.policy, snapshot_expires_at=self.now + 1)), "operator_expired")
        for value in (True, 2000000000.0, "2000000000"):
            self.deny(lambda: self.verify(self.token({**self.claims, "iat": value})), "operator_claim_denied")
        self.deny(lambda: self.verify(now=True), "operator_invalid_policy")

    def test_duplicate_claims_bad_bytes_and_unbounded_records_are_denied(self):
        payload = json.dumps(self.claims, separators=(",", ":")).encode()
        duplicate = payload[:-1] + b',"oid":"other"}'
        token = jwt.PyJWS().encode(duplicate, self.key, algorithm="RS256", headers={"kid": self.pin.kid})
        self.deny(lambda: self.verify(token), "operator_invalid_token")
        for raw in ("x.y", "x.y.z", "a" * 32769, self.token() + "=", "a.b.c.d"):
            self.deny(lambda: self.verify(raw), "operator_invalid_token")

    def test_policy_does_not_allow_implicit_all_users_keys_scopes_or_clock(self):
        for policy in (
            replace(self.policy, allowed_object_ids=frozenset()),
            replace(self.policy, signing_keys=(self.pin, self.pin)),
            replace(self.policy, purpose_scopes=("same",) * 4),
            replace(self.policy, tenant_id="common"),
            replace(self.policy, api_client_id=self.policy.browser_client_id),
            replace(self.policy, clock_uncertainty_seconds=True),
        ):
            self.deny(lambda: self.verify(policy=policy), "operator_invalid_policy")

    def test_optional_import_is_stdlib_only_and_no_base_model_path_is_wired(self):
        code = """
import sys
import fabric_delivery_core
assert 'fabric_delivery_operator_access' not in sys.modules
import fabric_delivery_operator_access
for prefix in ('jwt', 'cryptography', 'requests', 'azure', 'webauthn', 'agent_framework', 'openai'):
    assert not any(name == prefix or name.startswith(prefix + '.') for name in sys.modules), prefix
"""
        env = {
            key: value for key, value in os.environ.items()
            if key.upper() in ("SYSTEMROOT", "WINDIR", "TEMP", "TMP", "PATH", "PATHEXT")
        }
        env["PYTHONPATH"] = str(Path(__file__).resolve().parents[1] / "src")
        result = subprocess.run([sys.executable, "-B", "-c", code], env=env, capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main()
