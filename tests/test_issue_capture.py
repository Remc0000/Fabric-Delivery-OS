from contextlib import ExitStack
from dataclasses import replace
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

from fabric_delivery_core.github_approval import GitHubInstallationToken, GitHubReadClient
from fabric_delivery_core.request_registry import SQLiteRequestRegistry
from fabric_delivery_issue_capture import IssueCaptureDenied, IssueCaptureTarget, capture_issue
import fabric_delivery_issue_capture._capture as module


class Response:
    def __init__(self, value, status=200):
        self.content = value if type(value) is bytes else json.dumps(value).encode()
        self.status_code = status
        self.links = {}

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def iter_content(self, **_):
        yield self.content


class IssueCaptureTests(unittest.TestCase):
    def setUp(self):
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        self.now = 2000000000
        self.stack.enter_context(patch.object(module, "_now", side_effect=lambda: self.now))
        self.network = self.stack.enter_context(patch("socket.socket", side_effect=AssertionError("Live network forbidden")))
        self.register = self.stack.enter_context(patch.object(SQLiteRequestRegistry, "register", side_effect=AssertionError("Intake forbidden")))
        self.target = IssueCaptureTarget("synthetic-owner", 101, "private-solution", 202, 60, 65536)
        self.route = "https://api.github.com/repos/synthetic-owner/private-solution"
        self.repository = {
            "id": 202, "private": True, "name": "private-solution",
            "full_name": "synthetic-owner/private-solution",
            "owner": {"login": "synthetic-owner", "id": 101},
        }
        self.issue = {
            "id": 303, "number": 7, "state": "open", "title": "Synthetic failure",
            "body": "private synthetic canary", "updated_at": "2033-05-18T03:33:10Z",
            "repository_url": self.route, "url": self.route + "/issues/7",
            "user": {"id": 404, "type": "User"},
        }
        self.client = GitHubReadClient(
            lambda: GitHubInstallationToken("ghs_synthetic_only", 2000000900),
            clock=lambda: 2000000000,
        )
        self.addCleanup(self.client.close)
        self.responses = [self.repository, self.issue, self.issue, self.repository]
        self.calls = []
        self.change_clock = None
        self.transport = self.stack.enter_context(patch.object(self.client._session, "get", side_effect=self.get))

    def tearDown(self):
        self.network.assert_not_called()
        self.register.assert_not_called()

    def get(self, url, **kwargs):
        self.calls.append((url, kwargs))
        if self.change_clock is not None and len(self.calls) == self.change_clock[0]:
            self.now = self.change_clock[1]
        value = self.responses[len(self.calls) - 1]
        return value if type(value) is Response else Response(value)

    def capture(self, **changes):
        return capture_issue(self.client, replace(self.target, **changes), 7)

    def deny(self, call, reason=None):
        with self.assertRaises(IssueCaptureDenied) as caught:
            call()
        if reason:
            self.assertEqual(caught.exception.reason, reason)
        self.assertNotIn("canary", str(caught.exception))
        return caught.exception.reason

    def test_exact_four_get_capture_is_inert_private_and_non_authoritative(self):
        result = self.capture()
        self.assertEqual([call[0] for call in self.calls], [
            self.route, self.route + "/issues/7", self.route + "/issues/7", self.route,
        ])
        self.assertEqual(result.snapshot.repository_id, 202)
        self.assertEqual(result.snapshot.body, self.issue["body"])
        self.assertNotIn("canary", repr(result))
        receipt = json.loads(result.to_json())
        self.assertNotIn("canary", result.to_json())
        self.assertNotIn("private-solution", result.to_json())
        self.assertEqual(receipt["snapshot_digest"], result.snapshot.digest)
        self.assertIs(receipt["human_scope_verified"], False)
        self.assertIs(receipt["registry_updated"], False)
        self.assertIs(result.execution_enabled, False)
        for _, options in self.calls:
            self.assertFalse(options["allow_redirects"])
            self.assertTrue(options["verify"])
            self.assertEqual(options["headers"]["X-GitHub-Api-Version"], "2022-11-28")

    def test_initial_repository_binding_or_private_flag_mismatch_stops_after_one_get(self):
        for change in ({"id": True}, {"id": 999}, {"private": 1}, {"private": False},
                       {"owner": {"id": 999, "login": "synthetic-owner"}}, {"name": "other"}):
            with self.subTest(change=change):
                self.calls.clear()
                self.responses[0] = {**self.repository, **change}
                self.deny(self.capture, "capture_repository_denied")
                self.assertEqual(len(self.calls), 1)

    def test_final_repository_transfer_or_visibility_drift_cannot_return_capture(self):
        self.responses[3] = {**self.repository, "private": False}
        self.deny(self.capture, "capture_repository_denied")
        self.assertEqual(len(self.calls), 4)

    def test_pr_closed_wrong_route_and_malformed_author_are_denied(self):
        for change in ({"pull_request": {}}, {"state": "closed"}, {"number": True},
                       {"url": self.route + "/issues/8"}, {"repository_url": "https://other.invalid"},
                       {"user": None}, {"user": {"id": True, "type": "User"}},
                       {"updated_at": "not-a-date"}):
            with self.subTest(change=change):
                self.calls.clear()
                self.responses[1] = {**self.issue, **change}
                self.deny(self.capture, "capture_issue_denied")
                self.assertEqual(len(self.calls), 2)

    def test_second_selected_field_or_global_issue_id_drift_denies_before_final_get(self):
        for change in ({"id": 999}, {"body": "changed"}, {"title": "changed"},
                       {"user": {"id": 999, "type": "User"}}):
            with self.subTest(change=change):
                self.calls.clear()
                self.responses[2] = {**self.issue, **change}
                self.deny(self.capture, "capture_drift_denied")
                self.assertEqual(len(self.calls), 3)

    def test_unknown_payload_fields_and_null_body_do_not_become_authority(self):
        issue = {**self.issue, "body": None, "opaque_future_claim": {"approval": True}}
        self.responses = [self.repository, issue, issue, self.repository]
        result = self.capture()
        self.assertIsNone(result.snapshot.body)
        self.assertIs(json.loads(result.to_json())["human_scope_verified"], False)

    def test_bot_author_remains_metadata_not_human_approval(self):
        issue = {**self.issue, "user": {"id": 404, "type": "Bot"}}
        self.responses = [self.repository, issue, issue, self.repository]
        result = self.capture()
        self.assertEqual(result.snapshot.author_type, "Bot")
        self.assertFalse(json.loads(result.to_json())["human_scope_verified"])

    def test_snapshot_bound_is_denied_before_second_issue_get(self):
        self.responses[1] = {**self.issue, "body": "x" * 600}
        self.deny(lambda: self.capture(max_snapshot_bytes=512), "capture_size_denied")
        self.assertEqual(len(self.calls), 2)

    def test_clock_reversal_and_capture_deadline_stop_without_more_reads(self):
        for now in (1999999999, 2000000060):
            with self.subTest(now=now):
                self.calls.clear()
                self.now = 2000000000
                self.change_clock = (1, now)
                self.deny(self.capture, "capture_window_denied")
                self.assertEqual(len(self.calls), 1)

    def test_future_updated_at_is_denied_not_normalized_to_now(self):
        self.responses[1] = {**self.issue, "updated_at": "2033-05-18T03:34:00Z"}
        self.deny(self.capture, "capture_window_denied")

    def test_redirect_denial_does_not_retry_or_disclose_body(self):
        self.responses[0] = Response(b"private canary", status=302)
        self.deny(self.capture, "capture_transport_denied")
        self.assertEqual(len(self.calls), 1)

    def test_duplicate_upstream_json_denies_before_normalization(self):
        self.responses[1] = Response(b'{"id":303,"id":303}')
        self.deny(self.capture, "capture_transport_denied")
        self.assertEqual(len(self.calls), 2)

    def test_invalid_route_or_fake_client_never_reaches_transport(self):
        for changes in ({"owner": "../outside"}, {"repository": ".."}, {"owner_id": True},
                        {"repository_id": 0}, {"max_capture_seconds": True}):
            self.deny(lambda: self.capture(**changes), "capture_target_denied")
        self.deny(lambda: capture_issue(object(), self.target, 7), "capture_client_denied")
        self.transport.assert_not_called()

    def test_optional_import_is_stdlib_only_and_not_core_or_model_wiring(self):
        code = """
import sys
import fabric_delivery_core
assert 'fabric_delivery_issue_capture' not in sys.modules
import fabric_delivery_issue_capture
assert not any(name.startswith(('requests', 'jwt', 'cryptography', 'azure',
    'agent_framework', 'openai', 'webauthn')) for name in sys.modules)
"""
        env = {key: value for key, value in os.environ.items()
               if key.upper() in ("SYSTEMROOT", "WINDIR", "PATH", "PATHEXT", "TEMP", "TMP", "OS")}
        env["PYTHONPATH"] = str(Path(__file__).resolve().parents[1] / "src")
        result = subprocess.run([sys.executable, "-B", "-c", code], env=env,
                                capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main()
