"""Private-host CLI redaction/local-only checks; no activation or live proof."""

from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
from pathlib import Path
import sqlite3
import unittest
from unittest.mock import patch

from fabric_delivery_core import agent_host as host
from fabric_delivery_core import host_operator
from fabric_delivery_core.agent_runtime import RuntimeDenied
from fabric_delivery_core.operator import main as offline_main
from test_agent_host import HostSyntheticFixture


class HostOperatorTests(HostSyntheticFixture):
    def setUp(self):
        super().setUp()
        self.config_path = self.directory / "SYNTHETIC_PRIVATE_CONFIG.json"
        self.config_path.write_bytes(json.dumps(self.config_data).encode("utf-8"))

    def invoke(self, *args):
        stdout, stderr = StringIO(), StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            code = host_operator.main(list(args))
        output = stdout.getvalue()
        return code, json.loads(output), output + stderr.getvalue()

    def assert_redacted(self, output):
        for secret in (
            str(self.directory), str(self.config_path),
            self.policy.installation_id, self.policy.solution_id,
            self.proposed.manifest.request_id, self.ready.execution_id,
            self.proposed.manifest.input_digest, self.profile.digest,
            self.runtime_config.tenant_id, self.runtime_config.managed_identity_client_id,
            self.runtime_config.managed_identity_object_id, self.runtime_config.endpoint,
            self.runtime_config.instructions, self.prompt, self.result.text,
        ):
            self.assertNotIn(secret, output)

    def storage_bytes(self):
        return {p.name: p.read_bytes() for p in self.directory.glob("*.sqlite3")}

    def test_local_preflight_is_blocked_readonly_and_never_runs_worker(self):
        before = self.storage_bytes()
        with patch.object(host, "run_agent_once", side_effect=AssertionError(
            "preflight must not invoke a runtime",
        )), patch.object(host, "SQLiteRequestRegistry", side_effect=AssertionError), \
                patch.object(host, "SQLiteAuthorizationStore", side_effect=AssertionError), \
                patch.object(host, "SQLiteSpendStore", side_effect=AssertionError), \
                patch.object(host, "_BoundDispatchStore", side_effect=AssertionError):
            code, report, output = self.invoke("preflight", "--config", str(self.config_path))
        self.assertEqual(code, 3)
        self.assertEqual(before, self.storage_bytes())
        self.assertFalse(list(self.output_directory.iterdir()))
        self.assert_redacted(output)
        self.assertIs(report["offline_checks_passed"], True)
        self.assertIs(report["execution_enabled"], False)
        self.assertEqual(report["scope"], "offline_only")
        self.assertEqual(report["live_execution"], "unsupported")
        self.assertEqual([check["name"] for check in report["checks"]],
                         ["config", "sdk", "files", "framework_snapshot"])
        self.assertEqual(len(report["live_blockers"]), 6)

    def test_invalid_config_json_utf8_oversize_schema_fail_redacted_without_storage(self):
        invalid = (
            b"{", b"\xff", b"x" * (1024 * 1024 + 1),
            b'{"schema_version":true}',
            json.dumps(self.config_data | {"grant": "SYNTHETIC_PRIVATE_GRANT"}).encode(),
            json.dumps(self.config_data | {"schema_version": 2}).encode(),
            (json.dumps(self.config_data)[:-1] + ',"schema_version":1}').encode(),
        )
        before = self.storage_bytes()
        with patch.object(host, "run_agent_once", side_effect=AssertionError):
            for raw in invalid:
                self.config_path.write_bytes(raw)
                for command in (("preflight",), ("run-one", "--request",
                                                self.proposed.manifest.request_id)):
                    with self.subTest(raw=raw[:20], command=command[0]):
                        code, report, output = self.invoke(
                            *command, "--config", str(self.config_path),
                        )
                        self.assertEqual(code, 2)
                        self.assert_redacted(output)
                        self.assertNotIn("SYNTHETIC_PRIVATE_GRANT", output)
        self.assertEqual(before, self.storage_bytes())
        self.assert_held("ready")

    def test_missing_config_never_initializes_files_and_does_not_echo_path(self):
        missing = self.directory / "SYNTHETIC_PRIVATE_MISSING.json"
        before = self.storage_bytes()
        code, report, output = self.invoke("preflight", "--config", str(missing))
        self.assertEqual(code, 2)
        self.assertNotIn(str(missing), output)
        self.assert_redacted(output)
        self.assertFalse(missing.exists())
        self.assertEqual(before, self.storage_bytes())

    def test_framework_digest_is_public_readonly_and_has_no_private_arguments(self):
        before = self.storage_bytes()
        with patch.object(sqlite3, "connect", side_effect=AssertionError(
            "public code hash must not open private storage",
        )), patch.object(host, "run_agent_once", side_effect=AssertionError):
            code, result, output = self.invoke("framework-digest")
        self.assertEqual(code, 0)
        self.assertEqual(result, {
            "schema_version": 1, "framework_digest": host.framework_snapshot_digest(),
        })
        self.assertEqual(before, self.storage_bytes())
        self.assert_redacted(output)

    def test_run_one_uses_only_existing_ready_work_and_redacts_private_result(self):
        with patch.object(host, "run_agent_once", return_value=self.result) as provider:
            code, result, output = self.invoke(
                "run-one", "--config", str(self.config_path),
                "--request", self.proposed.manifest.request_id,
            )
        self.assertEqual(code, 0)
        provider.assert_called_once()
        self.assertEqual(self.row()["state"], "succeeded")
        self.assert_redacted(output)
        with patch.object(host, "run_agent_once", side_effect=AssertionError):
            code, result, output = self.invoke(
                "run-one", "--config", str(self.config_path),
                "--request", self.proposed.manifest.request_id,
            )
        self.assertEqual(code, 2)
        self.assert_redacted(output)
        self.assertEqual(self.row()["state"], "succeeded")

    def test_runtime_failure_and_unknown_exception_are_sanitized(self):
        for failure in (
            RuntimeDenied("runtime_usage_unknown"),
            OSError("SYNTHETIC_PRIVATE_PROVIDER_DIAGNOSTIC"),
        ):
            proposed = self.make_request()
            binding = self.bootstrap(proposed)
            ready = self.outbox.enqueue(proposed, binding, self.profile)
            with patch.object(host, "run_agent_once", side_effect=failure):
                code, result, output = self.invoke(
                    "run-one", "--config", str(self.config_path),
                    "--request", proposed.manifest.request_id,
                )
            self.assertEqual(code, 2)
            self.assertNotIn(proposed.manifest.request_id, output)
            self.assertNotIn(ready.execution_id, output)
            self.assertNotIn("SYNTHETIC_PRIVATE_PROVIDER_DIAGNOSTIC", output)
            self.assert_redacted(output)
            self.assertEqual(self.open_outbox().receipt(proposed.manifest.request_id)["state"],
                             "unknown")

    def test_bad_cli_arguments_are_never_echoed_or_interpreted_as_authority(self):
        before = self.storage_bytes()
        for args in (
            ("SYNTHETIC_PRIVATE_UNKNOWN_COMMAND",),
            ("preflight", "--conf", str(self.config_path)),
            ("run-one", "--config", str(self.config_path)),
            ("run-one", "--config", str(self.config_path), "--request",
             self.proposed.manifest.request_id, "--grant", "SYNTHETIC_PRIVATE_GRANT"),
            ("framework-digest", "--config", str(self.config_path)),
        ):
            with self.subTest(command=args[0]), \
                    patch.object(host, "run_agent_once", side_effect=AssertionError):
                code, result, output = self.invoke(*args)
            self.assertEqual(code, 2)
            self.assertEqual(result["reason"], "host_arguments_invalid")
            self.assert_redacted(output)
            self.assertNotIn("SYNTHETIC_PRIVATE_GRANT", output)
            self.assertNotIn("SYNTHETIC_PRIVATE_UNKNOWN_COMMAND", output)
        self.assertEqual(before, self.storage_bytes())
        self.assert_held("ready")

    def test_preflight_sdk_metadata_failure_is_closed_and_does_not_touch_stores(self):
        before = self.storage_bytes()
        for failure, reason in (
            (RuntimeDenied("runtime_sdk_unavailable"), "runtime_sdk_unavailable"),
            (RuntimeDenied("runtime_sdk_version_mismatch"), "runtime_sdk_version_mismatch"),
            (OSError("SYNTHETIC_PRIVATE_METADATA_PATH"), "runtime_sdk_metadata_unusable"),
        ):
            with self.subTest(reason=reason), \
                    patch.object(host_operator, "_check_versions", side_effect=failure):
                code, report, output = self.invoke(
                    "preflight", "--config", str(self.config_path),
                )
            self.assertEqual(code, 2)
            self.assertIs(report["offline_checks_passed"], False)
            self.assertEqual(report["checks"][1]["reason"], reason)
            self.assert_redacted(output)
            self.assertNotIn("SYNTHETIC_PRIVATE_METADATA_PATH", output)
        self.assertEqual(before, self.storage_bytes())
        self.assertFalse(list(self.output_directory.iterdir()))

    def test_existing_offline_cli_keeps_local_validation_without_host_execution(self):
        path = self.directory / "synthetic-manifest.json"
        path.write_bytes(self.proposed.manifest.to_json().encode("utf-8"))
        output = StringIO()
        with patch.object(host, "run_agent_once", side_effect=AssertionError), \
                redirect_stdout(output):
            code = offline_main(["validate-manifest", str(path)])
        self.assertEqual(code, 0)
        result = json.loads(output.getvalue())
        self.assertIs(result["execution_enabled"], False)
        self.assertEqual(result["live_execution"], "unsupported")
        self.assert_held("ready")


if __name__ == "__main__":
    unittest.main()
