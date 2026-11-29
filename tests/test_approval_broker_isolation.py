"""Fresh-interpreter import and legacy CLI authority boundaries, entirely offline."""

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import textwrap
import unittest


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
TEMP = ROOT / ".build" / "runtime-temp"
PRIVATE_MARKER = "SYNTHETIC_PRIVATE_APPROVAL_MUST_NOT_BE_ECHOED"

# This runs before any package import, in an actual -B -S interpreter. Fail
# even if an entrypoint catches a denied effect and emits a sanitized error.
ISOLATED_GUARDS = r"""
import importlib.abc
import json
import os
from pathlib import Path
import socket
import sqlite3
import sys
import urllib.request
from contextlib import ExitStack
from unittest.mock import patch

sys.path[:] = [
    p for p in sys.path
    if p and "site-packages" not in p.lower() and "dist-packages" not in p.lower()
]
sys.path.insert(0, sys.argv.pop(1))
assert sys.flags.no_site and sys.flags.dont_write_bytecode
optional = (
    "requests", "jwt", "cryptography", "agent_framework", "azure",
    "openai", "httpx2", "pyspark",
)
attempts = []

class OptionalDenied(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if any(fullname == p or fullname.startswith(p + ".") for p in optional):
            attempts.append("optional_import:" + fullname)
            raise AssertionError("optional dependency used")

sys.meta_path.insert(0, OptionalDenied())
credentials = Path(os.environ["AZURE_CONFIG_DIR"]).resolve()

def denied(*args, **kwargs):
    attempts.append("external_or_authority_effect")
    raise AssertionError("effect forbidden in isolation probe")

def audit(event, args):
    if event == "open":
        path, mode, flags = args
        if flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND):
            denied()
        if isinstance(path, (str, bytes)):
            resolved = Path(os.fsdecode(path)).resolve()
            if resolved == credentials or credentials in resolved.parents:
                denied()
    elif event in (
        "os.mkdir", "os.remove", "os.rmdir", "os.rename",
        "socket.connect", "socket.getaddrinfo", "subprocess.Popen",
    ):
        denied()

sys.addaudithook(audit)

def assert_clean():
    assert not attempts, attempts
    assert not any(
        name == p or name.startswith(p + ".")
        for name in sys.modules for p in optional
    )

with ExitStack() as guards:
    for target in (
        "sqlite3.connect", "socket.create_connection", "urllib.request.urlopen",
    ):
        guards.enter_context(patch(target, side_effect=denied))
    try:
        __PROBE__
    finally:
        assert_clean()
"""


class ApprovalBrokerIsolationTests(unittest.TestCase):
    """No native verification or handoff lifecycle coverage belongs here."""

    def setUp(self):
        TEMP.mkdir(parents=True, exist_ok=True)
        self.workspace = tempfile.TemporaryDirectory(
            prefix="broker-isolation-", dir=TEMP,
        )
        self.addCleanup(self.workspace.cleanup)
        self.directory = Path(self.workspace.name)
        self.credentials = self.directory / "credentials"
        self.credentials.mkdir()
        (self.credentials / "azureProfile.json").write_text(
            '{"synthetic_private_sentinel":true}', encoding="utf-8",
        )
        self.env = {
            key: value for key, value in os.environ.items()
            if not key.upper().startswith(
                ("PYTHON", "AZURE", "OPENAI", "FOUNDRY", "OTEL", "GITHUB", "GH_")
            )
        }
        self.env.update({
            "PYTHONDONTWRITEBYTECODE": "1",
            "OTEL_SDK_DISABLED": "true",
            "TEMP": str(TEMP),
            "TMP": str(TEMP),
            "HOME": str(self.credentials),
            "USERPROFILE": str(self.credentials),
            "AZURE_CONFIG_DIR": str(self.credentials),
        })

    def snapshot(self):
        return {
            str(path.relative_to(self.directory)): (
                path.read_bytes() if path.is_file() else None
            )
            for path in self.directory.rglob("*")
        }

    def probe(self, body, *, expected_code=0):
        before = self.snapshot()
        script = ISOLATED_GUARDS.replace(
            "        __PROBE__", textwrap.indent(textwrap.dedent(body).strip(), "        "),
        )
        result = subprocess.run(
            [sys.executable, "-B", "-S", "-c", script, str(SRC)],
            cwd=self.directory, env=self.env, capture_output=True,
            text=True, timeout=30, check=False,
        )
        # Bound failure diagnostics; these probes must not emit provider data.
        self.assertLess(len(result.stdout), 16_384)
        self.assertLess(len(result.stderr), 16_384)
        self.assertEqual(
            result.returncode, expected_code,
            (result.stdout + result.stderr)[:4_096],
        )
        self.assertEqual(result.stderr, "")
        self.assertEqual(self.snapshot(), before)
        return result.stdout

    def cli(self, module, arguments):
        return self.probe(f"""
            import runpy
            # Source-only APIs are not implicit enrollment/worker callbacks.
            import fabric_delivery_core.approval_broker as broker
            import fabric_delivery_core.approval_handoff as handoff
            guards.enter_context(patch.object(
                broker.SQLiteApprovalBrokerStore, "__init__", side_effect=denied))
            guards.enter_context(patch.object(
                handoff, "enqueue_external_approval", side_effect=denied))
            guards.enter_context(patch(
                "fabric_delivery_core.agent_host.run_private_analysis_once",
                side_effect=denied))
            sys.argv = [{module!r}] + {arguments!r}
            runpy.run_module({module!r}, run_name="__main__", alter_sys=True)
        """, expected_code=2)

    def test_base_import_remains_sdk_free_and_effect_free(self):
        output = self.probe("""
            import fabric_delivery_core
            assert callable(fabric_delivery_core.sha256_digest)
            assert callable(fabric_delivery_core.run_agent_once)
            assert callable(fabric_delivery_core.preflight_runtime)
            print(json.dumps({"base_import": "offline"}))
        """)
        self.assertEqual(json.loads(output), {"base_import": "offline"})

    def test_new_modules_import_without_native_dependencies_or_state(self):
        output = self.probe("""
            import fabric_delivery_core.approval_broker as broker
            import fabric_delivery_core.approval_handoff as handoff
            assert callable(broker.SQLiteApprovalBrokerStore)
            assert callable(handoff.enqueue_external_approval)
            print(json.dumps({"broker_import": "offline"}))
        """)
        self.assertEqual(json.loads(output), {"broker_import": "offline"})

    def test_old_offline_manifest_entrypoint_stays_offline_after_broker_import(self):
        # Reuse only the established synthetic envelope, not any new grant.
        from test_authorization import manifest
        request = manifest()
        private_path = self.directory / "synthetic-manifest.json"
        private_path.write_text(request.to_json(), encoding="utf-8")
        output = self.probe(f"""
            import runpy
            import fabric_delivery_core.approval_broker
            import fabric_delivery_core.approval_handoff
            guards.enter_context(patch(
                "fabric_delivery_core.preflight.time.time_ns",
                return_value={request.created_at + 1} * 1_000_000_000))
            sys.argv = ["fabric-delivery", "validate-manifest", {str(private_path)!r}]
            runpy.run_module("fabric_delivery_core", run_name="__main__", alter_sys=True)
        """)
        report = json.loads(output)
        self.assertTrue(report["offline_checks_passed"])
        self.assertIs(report["execution_enabled"], False)
        self.assertEqual(report["live_execution"], "unsupported")
        self.assertNotIn(request.request_id, output)

    def test_offline_cli_refuses_json_authority_without_enrollment_or_execution(self):
        payload = json.dumps({"approval": PRIVATE_MARKER, "grant": PRIVATE_MARKER})
        cases = (
            ["self-test-dispatch", "--approval-json", payload],
            ["demo-delivery", "--grant-json", payload],
            ["register-approval", payload],
            ["preflight", "--manifest", PRIVATE_MARKER, "--grant", payload],
        )
        for arguments in cases:
            with self.subTest(command=arguments[0]):
                output = self.cli("fabric_delivery_core", arguments)
                report = json.loads(output)
                self.assertEqual(report["checks"][0]["reason"], "invalid_arguments")
                self.assertIs(report["execution_enabled"], False)
                self.assertEqual(report["live_execution"], "unsupported")
                self.assertNotIn(PRIVATE_MARKER, output)

    def test_separate_agent_cli_refuses_json_authority_and_malformed_run(self):
        payload = json.dumps({"grant": PRIVATE_MARKER})
        cases = (
            ["run-one", "--config", PRIVATE_MARKER, "--request", PRIVATE_MARKER,
             "--grant-json", payload],
            ["preflight", "--approval-json", payload],
            ["register-approval", payload],
        )
        for arguments in cases:
            with self.subTest(command=arguments[0]):
                output = self.cli("fabric_delivery_core.host_operator", arguments)
                report = json.loads(output)
                self.assertEqual(report["status"], "denied")
                self.assertEqual(report["reason"], "host_arguments_invalid")
                self.assertNotIn(PRIVATE_MARKER, output)


if __name__ == "__main__":
    unittest.main()
