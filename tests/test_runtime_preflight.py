"""Synthetic offline runtime preflight tests; no live or SDK-execution proof."""

from contextlib import ExitStack
from dataclasses import asdict
from importlib import metadata
import builtins
import importlib
import json
from pathlib import Path
import shutil
import unittest
from unittest.mock import patch
from uuid import uuid4

from fabric_delivery_core import agent_runtime, foundry_adapter
from fabric_delivery_core import runtime_preflight as preflight
from fabric_delivery_core.preflight import OfflineCheck, OfflineReport


class RuntimePreflightTests(unittest.TestCase):
    def setUp(self):
        # No tempfile/default user-profile state; every fixture is fresh in D:.
        root = Path(__file__).absolute().parents[1]
        if root.drive.upper() != "D:":
            raise RuntimeError("focused runtime preflight tests require D: state")
        self.directory = root / ".test-state" / str(uuid4())
        self.directory.mkdir(parents=True)
        self.addCleanup(self.clean_directory)
        self.config = agent_runtime.AgentRuntimeConfig(
            endpoint="https://synthetic-preflight.openai.azure.com",
            deployment="synthetic-private-model", api_version="2026-01-01",
            tenant_id=str(uuid4()), managed_identity_client_id=str(uuid4()),
            managed_identity_object_id=str(uuid4()), instructions="Private synthetic text.",
            max_input_bytes=1024, max_output_tokens=8, max_output_bytes=64,
        )
        self.path = self.directory / "private-config.json"
        self.path.write_text(self.config.to_json(), encoding="utf-8")
        stack = self.enterContext(ExitStack())
        self.versions = stack.enter_context(patch.object(
            foundry_adapter.metadata, "version",
            side_effect=lambda name: foundry_adapter.SDK_VERSIONS[name],
        ))
        # Importing or constructing SDK/auth/network/ledger/process services is
        # forbidden, even with valid config and synthetic installed metadata.
        self.forbidden = [
            stack.enter_context(patch(target, side_effect=AssertionError("forbidden effect")))
            for target in (
                "fabric_delivery_core.foundry_adapter.invoke_foundry",
                "fabric_delivery_core.foundry_adapter._http_client",
                "fabric_delivery_core.agent_runtime.run_agent_once",
                "fabric_delivery_core.agent_runtime._supervise",
                "fabric_delivery_core.agent_runtime._write_new",
                "multiprocessing.get_context", "subprocess.Popen",
                "socket.socket", "socket.create_connection", "sqlite3.connect",
            )
        ]
        original_import = builtins.__import__

        def guarded_import(name, *args, **kwargs):
            if name.split(".", 1)[0] in {
                "azure", "agent_framework", "openai", "httpx2", "httpx",
            }:
                raise AssertionError("SDK import forbidden")
            return original_import(name, *args, **kwargs)

        stack.enter_context(patch("builtins.__import__", side_effect=guarded_import))

    def clean_directory(self):
        shutil.rmtree(self.directory)
        try:
            self.directory.parent.rmdir()
        except OSError:
            pass

    def run_preflight(self, path=None):
        before = {p.name: p.read_bytes() for p in self.directory.iterdir() if p.is_file()}
        report = preflight.preflight_runtime(self.path if path is None else path)
        after = {p.name: p.read_bytes() for p in self.directory.iterdir() if p.is_file()}
        self.assertEqual(before, after)
        for service in self.forbidden:
            service.assert_not_called()
        payload = json.loads(report.to_json())
        self.assertEqual(set(payload), {
            "schema_version", "scope", "offline_checks_passed", "execution_enabled",
            "live_execution", "live_blockers", "checks",
        })
        self.assertEqual(payload["schema_version"], 1)
        self.assertEqual(payload["scope"], "offline_only")
        self.assertIs(payload["execution_enabled"], False)
        self.assertEqual(payload["live_execution"], "unsupported")
        self.assertEqual([c["name"] for c in payload["checks"]], [
            "config", "sdk", "worker_snapshot",
        ])
        for check in payload["checks"]:
            self.assertEqual(set(check), {"name", "status", "reason"})
        encoded = report.to_json()
        for private in (
            str(self.path), str(self.directory), self.config.endpoint,
            self.config.deployment, self.config.instructions, self.config.tenant_id,
            self.config.managed_identity_client_id, self.config.managed_identity_object_id,
            "PRIVATE_EXCEPTION", "a" * 64,
        ):
            self.assertNotIn(private, encoded)
        return report

    def assert_config_failure(self, reason, path=None):
        with patch.object(preflight, "runtime_worker_digest") as snapshot:
            report = self.run_preflight(path)
        snapshot.assert_not_called()
        self.assertFalse(report.offline_checks_passed)
        self.assertEqual(report.checks[0].reason, reason)
        self.assertEqual(report.checks[2], OfflineCheck(
            "worker_snapshot", "unknown", "runtime_config_context_unavailable",
        ))
        return report

    def test_valid_config_exact_metadata_actual_worker_readability(self):
        report = self.run_preflight()
        self.assertIsInstance(report, OfflineReport)
        self.assertTrue(report.offline_checks_passed)
        self.assertEqual(report.checks, (
            OfflineCheck("config", "ready", "runtime_config_schema_only"),
            OfflineCheck("sdk", "ready", "runtime_sdk_exact_metadata_only"),
            OfflineCheck("worker_snapshot", "ready", "runtime_worker_bytes_readable_only"),
        ))
        self.assertEqual(
            [call.args[0] for call in self.versions.call_args_list],
            list(foundry_adapter.SDK_VERSIONS),
        )
        self.assertEqual(json.loads(report.to_json())["live_blockers"], [
            "actual_managed_identity_and_model_authentication_unproved",
            "current_input_policy_native_claim_and_freshness_unproved",
            "private_host_and_acl_unproved",
            "ledger_scheduling_and_usage_joining_unproved",
            "sdk_origin_and_supply_chain_unproved",
            "unloaded_expertise_unproved",
        ])

    def test_snapshot_digest_is_not_returned(self):
        with patch.object(preflight, "runtime_worker_digest", return_value="a" * 64) as digest:
            self.assertTrue(self.run_preflight().offline_checks_passed)
        digest.assert_called_once_with(self.config)

    def test_each_sdk_exact_pin_is_required(self):
        for distribution in foundry_adapter.SDK_VERSIONS:
            with self.subTest(distribution=distribution):
                self.versions.side_effect = lambda name: (
                    "PRIVATE_EXCEPTION" if name == distribution
                    else foundry_adapter.SDK_VERSIONS[name]
                )
                report = self.run_preflight()
                self.assertFalse(report.offline_checks_passed)
                self.assertEqual(report.checks[1], OfflineCheck(
                    "sdk", "incompatible", "runtime_sdk_version_mismatch",
                ))

    def test_each_missing_sdk_is_redacted(self):
        for distribution in foundry_adapter.SDK_VERSIONS:
            with self.subTest(distribution=distribution):
                def version(name):
                    if name == distribution:
                        raise metadata.PackageNotFoundError("PRIVATE_EXCEPTION")
                    return foundry_adapter.SDK_VERSIONS[name]
                self.versions.side_effect = version
                report = self.run_preflight()
                self.assertFalse(report.offline_checks_passed)
                self.assertEqual(report.checks[1], OfflineCheck(
                    "sdk", "missing", "runtime_sdk_unavailable",
                ))

    def test_sdk_import_and_permission_failures_are_redacted(self):
        for exception in (
            ImportError("PRIVATE_EXCEPTION"), PermissionError("PRIVATE_EXCEPTION"),
            RuntimeError("PRIVATE_EXCEPTION"),
        ):
            with self.subTest(exception=type(exception)):
                self.versions.side_effect = exception
                report = self.run_preflight()
                self.assertFalse(report.offline_checks_passed)
                self.assertEqual(report.checks[1].reason, "runtime_sdk_metadata_unusable")

    def test_missing_config(self):
        self.path.unlink()
        self.assert_config_failure("runtime_config_unreadable")

    def test_config_permission_failure_is_redacted(self):
        with patch.object(preflight.os, "open", side_effect=PermissionError("PRIVATE_EXCEPTION")):
            self.assert_config_failure("runtime_config_unreadable")

    def test_malformed_duplicate_nonfinite_and_nonobject_json(self):
        good = self.config.to_json()
        for text in (
            "{", "null", "[]", good[:-1] + ',"schema_version":1}',
            good.replace('"max_output_tokens":8', '"max_output_tokens":NaN'),
            good.replace('"max_output_tokens":8', '"max_output_tokens":Infinity'),
            good.replace('"max_output_tokens":8', '"max_output_tokens":-Infinity'),
            good.replace('"max_output_tokens":8', '"max_output_tokens":1e999'),
        ):
            with self.subTest(text=text[:20]):
                self.path.write_text(text, encoding="utf-8")
                self.assert_config_failure("runtime_config_invalid")

    def test_unknown_and_each_missing_key(self):
        valid = asdict(self.config)
        variants = [dict(valid, private_unknown="PRIVATE_EXCEPTION")]
        variants += [
            {key: value for key, value in valid.items() if key != missing}
            for missing in valid
        ]
        for data in variants:
            with self.subTest(keys=tuple(data)):
                self.path.write_text(json.dumps(data), encoding="utf-8")
                self.assert_config_failure("runtime_config_invalid")

    def test_each_field_invalid_type(self):
        valid = asdict(self.config)
        for field, value in valid.items():
            for invalid in (None, [], {}, True, 1.5):
                with self.subTest(field=field, invalid=invalid):
                    self.path.write_text(
                        json.dumps(dict(valid, **{field: invalid})), encoding="utf-8",
                    )
                    self.assert_config_failure("runtime_config_invalid")

    def test_strict_utf8_bom_and_oversized(self):
        for data in (
            b"\xff", b"\xef\xbb\xbf" + self.config.to_json().encode(),
            b" " * (1_048_576 + 1),
        ):
            with self.subTest(size=len(data)):
                self.path.write_bytes(data)
                self.assert_config_failure("runtime_config_invalid")

    def test_exact_one_mib_is_accepted(self):
        data = self.config.to_json().encode()
        self.path.write_bytes(data + b" " * (1_048_576 - len(data)))
        self.assertTrue(self.run_preflight().offline_checks_passed)

    def test_unsafe_paths_rejected_before_filesystem_access(self):
        paths = (
            r"\\server\share\private.json", "//server/share/private.json",
            r"\\.\pipe\private", r"\\?\D:\private.json", r"\??\D:\private.json",
            r"D:private.json", r"\private.json", "NUL", "con.json", "COM1.txt",
            "LPT².json", "CLOCK$", "CONOUT$", "private.json:stream",
            "NUL .json", "COM1 .log",
            "private?.json", "private*.json", "private.json.", "private.json ",
            "private\x00.json", "https://private/config", "../private.json", "",
        )
        with patch.object(Path, "lstat", side_effect=AssertionError("path touched")) as touched:
            for path in paths:
                with self.subTest(path=path):
                    with patch.object(preflight, "runtime_worker_digest") as snapshot:
                        report = preflight.preflight_runtime(path)
                    self.assertEqual(report.checks[0].reason, "runtime_config_path_unsupported")
                    if path:
                        self.assertNotIn(path, report.to_json())
                    snapshot.assert_not_called()
            touched.assert_not_called()

    def test_network_volume_rejected_before_stat_or_open(self):
        with patch.object(preflight, "_local_drive", return_value=False), patch.object(
            Path, "lstat", side_effect=AssertionError("network stat"),
        ) as touched:
            report = preflight.preflight_runtime(self.path)
        touched.assert_not_called()
        self.assertEqual(report.checks[0].reason, "runtime_config_path_unsupported")

    def test_directory_and_reparse_points_are_not_input_files(self):
        self.assert_config_failure("runtime_config_path_unsupported", self.directory)
        original = Path.lstat

        class Reparse:
            st_mode = 0o040700
            st_file_attributes = 0x400

        for target in (self.path, self.directory):
            with self.subTest(target=target):
                def lstat(path, *args, **kwargs):
                    return Reparse() if path == target else original(path, *args, **kwargs)
                with patch.object(Path, "lstat", lstat):
                    self.assert_config_failure("runtime_config_path_unsupported")

    def test_symlink_file_and_ancestor_rejected_without_open(self):
        original = Path.lstat

        class Symlink:
            st_mode = 0o120777
            st_file_attributes = 0

        for target in (self.path, self.directory):
            with self.subTest(target=target):
                def lstat(path, *args, **kwargs):
                    return Symlink() if path == target else original(path, *args, **kwargs)
                with patch.object(Path, "lstat", lstat), patch.object(
                    preflight.os, "open", side_effect=AssertionError("link opened"),
                ) as opened:
                    self.assert_config_failure("runtime_config_path_unsupported")
                opened.assert_not_called()

    def test_descriptor_closes_and_worker_permission_failure_is_redacted(self):
        original_open = preflight.os.open
        descriptors = []

        def tracking_open(*args, **kwargs):
            descriptor = original_open(*args, **kwargs)
            descriptors.append(descriptor)
            return descriptor

        with patch.object(preflight.os, "open", side_effect=tracking_open), patch.object(
            preflight, "runtime_worker_digest", side_effect=PermissionError("PRIVATE_EXCEPTION"),
        ):
            report = self.run_preflight()
        self.assertEqual(report.checks[2].reason, "runtime_worker_snapshot_unreadable")
        self.assertFalse(report.offline_checks_passed)
        for descriptor in descriptors:
            with self.assertRaises(OSError):
                preflight.os.fstat(descriptor)

    def test_base_module_import_never_imports_sdk(self):
        importlib.reload(preflight)
        self.assertTrue(self.run_preflight().offline_checks_passed)

    def test_report_constructor_is_closed(self):
        valid = self.run_preflight().checks
        for checks in (
            valid[:2], tuple(reversed(valid)),
            (OfflineCheck("config", "ready", "PRIVATE_EXCEPTION"), *valid[1:]),
        ):
            with self.subTest(checks=checks):
                with self.assertRaises(ValueError):
                    preflight.RuntimePreflightReport(checks)


if __name__ == "__main__":
    unittest.main()
