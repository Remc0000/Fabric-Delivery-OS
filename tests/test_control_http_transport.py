"""Actual requests/urllib3 objects, synthetic responses only; no live dispatch."""

from dataclasses import replace
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

import requests
from urllib3._collections import HTTPHeaderDict
from urllib3.response import HTTPResponse

from fabric_delivery_control_dispatch import FixedRequest, RunLinkDenied, RunLinkStore, RunLinkTransportError, dispatch_body
from fabric_delivery_control_dispatch._run_link import _headers
from fabric_delivery_control_http import FixedControlHTTPTransport
from fabric_delivery_core.github_approval import GitHubInstallationToken
from test_control_run_link import API, CONTRACT, FakeGitHub, RUN_ID, T0, _request


def response(url, body=b"{}", status=200, headers=(("Content-Type", "application/json"),)):
    raw_headers = HTTPHeaderDict()
    for name, value in headers:
        raw_headers.add(name, value)
    result = requests.Response()
    result.status_code = status
    result.url = url
    result.raw = HTTPResponse(body=io.BytesIO(body), headers=raw_headers, preload_content=False, status=status)
    result.headers = requests.structures.CaseInsensitiveDict(raw_headers)
    return result


class ControlHTTPTest(unittest.TestCase):
    def setUp(self):
        self.network = patch("socket.socket", side_effect=AssertionError("Real network forbidden"))
        self.guard = self.network.start()
        self.addCleanup(self.network.stop)
        self.provider = Mock(return_value=GitHubInstallationToken("ghs_SYNTHETIC_ONLY", T0 + 3600))

    def tearDown(self):
        self.guard.assert_not_called()

    def client(self, **kwargs):
        client = FixedControlHTTPTransport(CONTRACT, self.provider, clock=kwargs.get("clock", lambda: T0))
        self.addCleanup(client.close)
        return client

    def get(self, url=API):
        return FixedRequest("GET", url, _headers(False))

    def post(self, body=None):
        return FixedRequest("POST", API + "/actions/workflows/3003/dispatches", _headers(True),
                            dispatch_body(CONTRACT, "A" * 32) if body is None else body)

    def test_actual_session_is_closed_to_ambient_auth_cookies_redirects_and_retries(self):
        client = self.client()
        client._session.cookies.set("ambient", "SYNTHETIC_PRIVATE")
        with patch.object(client._session, "request", return_value=response(API)) as http:
            result = client.send(self.get())
        self.assertEqual(result.body, b"{}")
        self.assertFalse(client._session.trust_env)
        self.assertIsNone(client._session.auth)
        self.assertEqual(set(client._session.adapters), {"https://api.github.com/"})
        self.assertEqual(client._session.adapters["https://api.github.com/"].max_retries.total, 0)
        self.assertEqual(dict(client._session.cookies), {})
        call = http.call_args
        self.assertEqual(call.args, ("GET", API))
        self.assertEqual(call.kwargs["headers"]["Authorization"], "Bearer ghs_SYNTHETIC_ONLY")
        self.assertNotIn("Cookie", call.kwargs["headers"])
        self.assertEqual({key: call.kwargs[key] for key in ("timeout", "allow_redirects", "stream", "verify")},
                         {"timeout": (5, 20), "allow_redirects": False, "stream": True, "verify": True})

    def test_out_of_contract_routes_and_mutated_packet_types_deny_before_provider(self):
        client = self.client()
        with patch.object(client._session, "request") as http:
            for url in (API + "/issues/1", API + "/actions/runs?per_page=100",
                        API + "/actions/runs/9223372036854775808", API + "/actions/runs/001",
                        API + "/contents/.github/workflows/control.yml?ref=" + "b" * 40,
                        API + "/../other/repo", API + "/git/ref/heads/other"):
                with self.subTest(url=url), self.assertRaises(RunLinkTransportError):
                    client.send(self.get(url))
            mutated = self.get()
            object.__setattr__(mutated, "url", [])
            with self.assertRaises(RunLinkTransportError):
                client.send(mutated)
            with self.assertRaises(RunLinkTransportError):
                client.send(replace(self.get(), headers=_headers(False) + (("X-Private", "forbidden"),)))
            http.assert_not_called()
        self.provider.assert_not_called()

    def test_only_exact_canonical_opaque_dispatch_body_is_sent(self):
        client = self.client()
        good = self.post()
        with patch.object(client._session, "request", return_value=response(good.url)) as http:
            client.send(good)
            self.assertEqual(http.call_args.kwargs["data"], good.body)
        self.provider.reset_mock()
        with patch.object(client._session, "request") as http:
            for bad in (b'{"ref":"main","inputs":{"fdo_correlation":"PRIVATE REQUEST"}}',
                        good.body + b" ", b'{"inputs":{},"ref":"main"}',
                        b'{"inputs":{"fdo_correlation":"' + b"A" * 32 + b'","private":"secret"},"ref":"main"}',
                        b'{"inputs":{"fdo_correlation":"' + b"A" * 32 + b'"},"ref":"other"}',
                        b"{}" * 3000, b"\xff", b"null"):
                with self.subTest(body=bad[:80]), self.assertRaises(RunLinkTransportError):
                    client.send(self.post(bad))
            http.assert_not_called()
        self.provider.assert_not_called()

    def test_provider_failure_expiry_and_clock_types_are_closed_before_http(self):
        client = self.client()
        with patch.object(client._session, "request") as http:
            for value in (None, "ghs_PRIVATE", GitHubInstallationToken("ghs_SYNTHETIC", T0)):
                self.provider.return_value = value
                with self.assertRaises(RunLinkTransportError):
                    client.send(self.get())
            self.provider.side_effect = RuntimeError("SYNTHETIC_SECRET_PROVIDER_DETAIL")
            with self.assertRaises(RunLinkTransportError) as error:
                client.send(self.get())
            self.assertNotIn("SECRET", str(error.exception))
            http.assert_not_called()
        invalid_clock = self.client(clock=lambda: True)
        self.provider.reset_mock()
        with self.assertRaises(RunLinkTransportError):
            invalid_clock.send(self.get())
        self.provider.assert_not_called()

    def test_response_duplicate_relevant_headers_preserved_and_private_headers_discarded(self):
        client = self.client()
        raw = response(API, headers=(("Content-Type", "application/json"),
                                    ("Content-Type", "text/plain"), ("Set-Cookie", "SYNTHETIC_SECRET")))
        with patch.object(client._session, "request", return_value=raw):
            result = client.send(self.get())
        self.assertEqual(result.headers, (("Content-Type", "application/json"), ("Content-Type", "text/plain")))
        self.assertNotIn("SECRET", repr(result))

    def test_body_bound_final_url_and_time_reversal_deny_without_retry(self):
        client = self.client()
        for raw in (response(API, b"x" * 1_048_577), response(API + "/other")):
            with patch.object(client._session, "request", return_value=raw) as http:
                with self.assertRaises(RunLinkTransportError):
                    client.send(self.get())
                self.assertEqual(http.call_count, 1)
        clock = Mock(side_effect=(T0, T0, T0 - 1))
        reversed_client = self.client(clock=clock)
        with patch.object(reversed_client._session, "request", return_value=response(API)) as http:
            with self.assertRaises(RunLinkTransportError):
                reversed_client.send(self.get())
            self.assertEqual(http.call_count, 1)

    def test_closed_client_has_no_provider_or_http_effect(self):
        client = self.client()
        client.close()
        with self.assertRaises(RunLinkTransportError):
            client.send(self.get())
        self.provider.assert_not_called()

    def integration(self, mode):
        root = Path(os.environ["TEMP"])
        with tempfile.TemporaryDirectory(dir=root) as directory:
            store = RunLinkStore(Path(directory))
            client, github, request = self.client(), FakeGitHub(), _request()
            calls = []

            def http(method, url, **kwargs):
                packet = FixedRequest(method, url, _headers(method == "POST"), kwargs["data"])
                calls.append(packet)
                if method == "POST" and mode == "timeout":
                    raise requests.Timeout("SYNTHETIC_PRIVATE_HTTP_DETAIL")
                fixed = github.send(packet)
                if method == "POST" and mode == "legacy":
                    return response(url, b"", 204)
                if method == "POST" and mode == "redirect":
                    return response(url, b"", 302, (("Location", "https://invalid.example/"),))
                return response(url, fixed.body, fixed.status, fixed.headers)

            with patch.object(client._session, "request", side_effect=http):
                if mode == "success":
                    result = store.dispatch_once(CONTRACT, request, client, clock=lambda: T0)
                    self.assertEqual((result.state, result.run_link.run_id), ("RUN_REGISTERED", RUN_ID))
                    self.assertFalse(result.execution_enabled)
                else:
                    with self.assertRaises(RunLinkDenied):
                        store.dispatch_once(CONTRACT, request, client, clock=lambda: T0)
                    self.assertEqual(store.inspect(request.request_id).state, "UNKNOWN")
                count = len(calls)
                with self.assertRaises(RunLinkDenied) as error:
                    store.dispatch_once(CONTRACT, request, client, clock=lambda: T0)
                self.assertEqual(error.exception.reason, "run_link_attempt_burned")
                self.assertEqual(len(calls), count)
            self.assertEqual(sum(packet.method == "POST" for packet in calls), 1)
            self.assertTrue(all(packet.url.startswith(API + "/") or packet.url == API for packet in calls))

    def test_existing_durable_run_link_with_actual_http_adapter_registers_without_authority(self):
        self.integration("success")

    def test_timeout_legacy_and_redirect_are_unknown_burned_attempts_without_retry(self):
        for mode in ("timeout", "legacy", "redirect"):
            with self.subTest(mode=mode):
                self.integration(mode)

    def test_import_does_not_load_requests_or_open_session(self):
        source = Path(__file__).resolve().parents[1] / "src"
        code = ("import sys; from unittest.mock import patch; "
                "p=patch('socket.socket',side_effect=AssertionError('Network forbidden')); g=p.start(); "
                "import fabric_delivery_control_http; "
                "assert 'requests' not in sys.modules; g.assert_not_called()")
        env = {key: value for key, value in os.environ.items()
               if key.upper() in {"SYSTEMROOT", "WINDIR", "PATH", "PATHEXT", "COMSPEC", "OS", "TEMP", "TMP"}}
        env["PYTHONPATH"] = str(source)
        result = subprocess.run([sys.executable, "-B", "-c", code], cwd=source.parent,
                                env=env, text=True, capture_output=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr)
