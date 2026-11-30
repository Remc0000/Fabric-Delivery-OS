"""Synthetic HTTP; actual RSA keys integrate with unchanged delegated verifier."""

import base64
from dataclasses import replace
from email.utils import formatdate
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import Mock, patch

import requests
from cryptography.hazmat.primitives.asymmetric import rsa

from fabric_delivery_entra_keys import EntraKeyDenied, FixedEntraKeyClient
from fabric_delivery_operator_access import verify_operator_access
from test_control_http_transport import response
import test_operator_access as fixtures


def encoded_int(number):
    return base64.urlsafe_b64encode(number.to_bytes((number.bit_length() + 7) // 8, "big")).rstrip(b"=").decode()


class EntraKeysTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fixtures.OperatorAccessTests.setUpClass()
        cls.other = rsa.generate_private_key(public_exponent=65537, key_size=2048)

    def setUp(self):
        self.fixture = fixtures.OperatorAccessTests()
        self.fixture.setUp()
        self.now = self.fixture.now
        self.tenant = self.fixture.policy.tenant_id
        self.issuer = "https://login.microsoftonline.com/" + self.tenant + "/v2.0"
        self.meta_url = self.issuer + "/.well-known/openid-configuration"
        self.keys_url = "https://login.microsoftonline.com/" + self.tenant + "/discovery/v2.0/keys"
        self.meta = {"issuer": self.issuer, "jwks_uri": self.keys_url}
        self.kid = self.fixture.pin.kid
        self.keys = {"keys": [self.jwk(self.fixture.key)]}
        self.headers = (("Content-Type", "application/json"),
                        ("Date", formatdate(self.now, usegmt=True)))
        self.guard = patch("socket.socket", side_effect=AssertionError("Real network forbidden"))
        self.socket = self.guard.start()
        self.addCleanup(self.guard.stop)

    def tearDown(self):
        self.socket.assert_not_called()

    def jwk(self, key):
        numbers = key.public_key().public_numbers()
        return {"kid": "synthetic-key", "kty": "RSA", "use": "sig",
                "n": encoded_int(numbers.n), "e": encoded_int(numbers.e),
                "issuer": "https://login.microsoftonline.com/{tenantid}/v2.0"}

    def client(self, **kwargs):
        client = FixedEntraKeyClient(self.tenant, clock=kwargs.pop("clock", lambda: self.now), **kwargs)
        self.addCleanup(client.close)
        return client

    def raw(self, url, data, headers=None):
        body = data if type(data) is bytes else json.dumps(data).encode()
        return response(url, body, headers=self.headers if headers is None else headers)

    def scripted(self, client, *, metadata=None, keys=None, second_keys=None, second_meta=None):
        values = [
            self.raw(self.meta_url, self.meta if metadata is None else metadata),
            self.raw(self.keys_url, self.keys if keys is None else keys),
            self.raw(self.keys_url, self.keys if second_keys is None else second_keys),
            self.raw(self.meta_url, self.meta if second_meta is None else second_meta),
        ]
        return patch.object(client._session, "request", side_effect=values)

    def test_four_exact_reads_return_real_pins_used_by_unchanged_delegated_verifier(self):
        client = self.client()
        client._session.cookies.set("ambient", "SYNTHETIC_PRIVATE")
        with self.scripted(client) as http:
            snapshot = client.fetch_keys((self.kid,))
        self.assertEqual([call.args for call in http.call_args_list],
                         [("GET", self.meta_url), ("GET", self.keys_url),
                          ("GET", self.keys_url), ("GET", self.meta_url)])
        for call in http.call_args_list:
            self.assertNotIn("Authorization", call.kwargs["headers"])
            self.assertNotIn("Cookie", call.kwargs["headers"])
            self.assertEqual(call.kwargs["timeout"], (5, 15))
            self.assertFalse(call.kwargs["allow_redirects"])
            self.assertTrue(call.kwargs["verify"])
        self.assertFalse(client._session.trust_env)
        self.assertIsNone(client._session.auth)
        self.assertEqual(set(client._session.adapters), {"https://login.microsoftonline.com/"})
        self.assertEqual(client._session.adapters["https://login.microsoftonline.com/"].max_retries.total, 0)
        self.assertEqual(dict(client._session.cookies), {})
        self.assertEqual(snapshot.keys, (self.fixture.pin,))
        self.assertEqual(snapshot.expires_at, self.now + 299)
        self.assertNotIn(self.tenant, snapshot.to_json())
        self.assertNotIn(self.kid, snapshot.to_json())
        policy = replace(self.fixture.policy, signing_keys=snapshot.keys,
                         snapshot_created_at=snapshot.created_at, snapshot_expires_at=snapshot.expires_at)
        evidence = verify_operator_access(self.fixture.token(), policy, purpose="enrollment", now=self.now + 2)
        self.assertFalse(evidence.execution_enabled)
        self.assertFalse(snapshot.execution_enabled)

    def test_alias_tenant_invalid_kids_closed_client_and_invalid_clock_do_not_read(self):
        for tenant in ("common", "organizations", self.tenant.upper(), self.tenant + "?appid=private", True):
            with self.subTest(tenant=tenant), self.assertRaises(EntraKeyDenied):
                FixedEntraKeyClient(tenant)
        client = self.client()
        with patch.object(client._session, "request") as http:
            for kids in ([], (), (self.kid, self.kid), (True,), ("https://invalid.example/key",), ("x" * 129,)):
                with self.subTest(kids=kids), self.assertRaises(EntraKeyDenied):
                    client.fetch_keys(kids)
            client.close()
            with self.assertRaises(EntraKeyDenied):
                client.fetch_keys((self.kid,))
            http.assert_not_called()
        clock_client = self.client(clock=lambda: True)
        with patch.object(clock_client._session, "request") as http:
            with self.assertRaises(EntraKeyDenied):
                clock_client.fetch_keys((self.kid,))
            http.assert_not_called()

    def test_foreign_metadata_jwks_or_custom_appid_is_never_followed(self):
        for mutation in ({"issuer": "https://login.microsoftonline.com/common/v2.0"},
                         {"jwks_uri": "https://invalid.example/private"},
                         {"jwks_uri": self.keys_url + "?appid=" + self.tenant},
                         {"jwks_uri": self.keys_url.replace(self.tenant, "common")}):
            client = self.client()
            with self.scripted(client, metadata={**self.meta, **mutation}) as http:
                with self.assertRaises(EntraKeyDenied):
                    client.fetch_keys((self.kid,))
                self.assertEqual(http.call_count, 1)

    def test_key_issuer_template_is_bounded_to_configured_tenant(self):
        client = self.client()
        concrete = {"keys": [{**self.keys["keys"][0], "issuer": self.issuer}]}
        with self.scripted(client, keys=concrete):
            self.assertEqual(client.fetch_keys((self.kid,)).keys, (self.fixture.pin,))
        for issuer in ("https://login.microsoftonline.com/9188040d-6c67-4c5b-b112-36a304b66dad/v2.0",
                       self.issuer + "/other", "https://login.microsoftonline.com/{tenant}/v2.0", None):
            bad = {"keys": [{**self.keys["keys"][0], "issuer": issuer}]}
            with self.scripted(client, keys=bad) as http:
                with self.assertRaises(EntraKeyDenied):
                    client.fetch_keys((self.kid,))
                self.assertEqual(http.call_count, 2)

    def test_duplicate_ids_private_keys_algorithms_and_bad_rsa_encodings_refuse(self):
        key = self.keys["keys"][0]
        bad_values = [
            {"keys": [key, key]}, {"keys": []},
            *({"keys": [{**key, **change}]} for change in (
                {"d": "SYNTHETIC_PRIVATE"}, {"kty": "oct"}, {"use": "enc"}, {"alg": "HS256"},
                {"key_ops": ["sign"]}, {"x5u": "https://invalid.example/key"},
                {"e": "Aw"}, {"n": "AQAB"}, {"n": key["n"] + "="}, {"kid": True},
            )),
        ]
        client = self.client()
        for keys in bad_values:
            with self.subTest(keys=keys), self.scripted(client, keys=keys) as http:
                with self.assertRaises(EntraKeyDenied):
                    client.fetch_keys((self.kid,))
                self.assertEqual(http.call_count, 2)

    def test_selected_rotation_or_removal_has_no_key_or_saved_fallback(self):
        client = self.client()
        for changed in ({"keys": [self.jwk(self.other)]},
                        {"keys": [{**self.keys["keys"][0], "kid": "other"}]}):
            with self.scripted(client, second_keys=changed) as http:
                with self.assertRaises(EntraKeyDenied):
                    client.fetch_keys((self.kid,))
                self.assertEqual(http.call_count, 3)
        with self.scripted(client) as http:
            client.fetch_keys((self.kid,))
            self.assertEqual(http.call_count, 4)
        with self.scripted(client, second_meta={**self.meta, "issuer": "changed"}) as http:
            with self.assertRaises(EntraKeyDenied):
                client.fetch_keys((self.kid,))
            self.assertEqual(http.call_count, 4)

    def test_old_future_duplicate_or_malformed_date_and_age_are_closed(self):
        bad_headers = [
            (("Date", formatdate(self.now - 301, usegmt=True)),),
            (("Date", formatdate(self.now + 6, usegmt=True)),),
            (("Date", "bad"),), (),
            (("Date", formatdate(self.now, usegmt=True)), ("Age", "300")),
            (("Date", formatdate(self.now, usegmt=True)), ("Age", "1.5")),
            (("Date", formatdate(self.now, usegmt=True)), ("Age", "-1")),
            (("Date", formatdate(self.now, usegmt=True)), ("Date", formatdate(self.now, usegmt=True))),
        ]
        client = self.client()
        for headers in bad_headers:
            raw = self.raw(self.meta_url, self.meta, (("Content-Type", "application/json"), *headers))
            with self.subTest(headers=headers), patch.object(client._session, "request", return_value=raw) as http:
                with self.assertRaises(EntraKeyDenied):
                    client.fetch_keys((self.kid,))
                self.assertEqual(http.call_count, 1)
        age_headers = self.headers + (("Age", "100"),)
        with patch.object(client._session, "request", side_effect=[
            self.raw(self.meta_url, self.meta, age_headers), self.raw(self.keys_url, self.keys),
            self.raw(self.keys_url, self.keys), self.raw(self.meta_url, self.meta),
        ]):
            self.assertEqual(client.fetch_keys((self.kid,)).expires_at, self.now + 199)

    def test_transport_ambiguity_duplicate_json_oversize_or_redirect_never_retry(self):
        client = self.client()
        for raw in (self.raw(self.meta_url, b'{"issuer":1,"issuer":2}'),
                    self.raw(self.meta_url, b"x" * 262145),
                    self.raw(self.meta_url, b"\xef\xbb\xbf{}"),
                    self.raw(self.meta_url, b'{"issuer":NaN}'),
                    self.raw(self.meta_url, self.meta, self.headers + (("Content-Type", "text/plain"),)),
                    response(self.meta_url, b"", 302, self.headers),
                    self.raw("https://invalid.example/redirected", self.meta)):
            with patch.object(client._session, "request", return_value=raw) as http:
                with self.assertRaises(EntraKeyDenied):
                    client.fetch_keys((self.kid,))
                self.assertEqual(http.call_count, 1)
        with patch.object(client._session, "request", side_effect=requests.Timeout("SYNTHETIC_SECRET")) as http:
            with self.assertRaises(EntraKeyDenied) as caught:
                client.fetch_keys((self.kid,))
            self.assertNotIn("SECRET", str(caught.exception))
            self.assertEqual(http.call_count, 1)

    def test_time_reversal_or_window_expiry_cannot_return_observation(self):
        client = self.client(clock=Mock(side_effect=(self.now, self.now, self.now - 1)))
        with self.scripted(client) as http:
            with self.assertRaises(EntraKeyDenied):
                client.fetch_keys((self.kid,))
            self.assertEqual(http.call_count, 1)
        calls = []
        long_client = self.client(clock=lambda: self.now + (30 if len(calls) >= 2 else 0))

        def delayed(method, url, **kwargs):
            calls.append(url)
            return self.raw(url, self.meta if url == self.meta_url else self.keys)

        with patch.object(long_client._session, "request", side_effect=delayed):
            with self.assertRaises(EntraKeyDenied):
                long_client.fetch_keys((self.kid,))
        self.assertEqual(len(calls), 2)

    def test_optional_installed_dependencies_remain_unloaded_at_import(self):
        env = {key: value for key, value in os.environ.items()
               if key.upper() in {"SYSTEMROOT", "WINDIR", "PATH", "PATHEXT", "COMSPEC", "OS", "TEMP", "TMP"}}
        env["PYTHONPATH"] = str(Path(__file__).resolve().parents[1] / "src")
        code = """
import sys
from unittest.mock import patch
with patch('socket.socket', side_effect=AssertionError('Network forbidden')) as guard:
    import fabric_delivery_core
    assert 'fabric_delivery_entra_keys' not in sys.modules
    import fabric_delivery_entra_keys
    for prefix in ('requests','jwt','cryptography','azure','agent_framework','openai'):
        assert not any(name == prefix or name.startswith(prefix + '.') for name in sys.modules), prefix
    guard.assert_not_called()
"""
        result = subprocess.run([sys.executable, "-B", "-c", code], env=env,
                                capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr)
