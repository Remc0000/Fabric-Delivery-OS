"""Opt-in-context Windows script regressions using real local Python/wheels.

Run with ``python -B -m unittest tests.test_private_host_scripts``. Required
local inputs are deliberately not replaced by mocks, downloads or skip-success.
Resolve scripts from this test file, not the imported package or working
directory, so installed-wheel suites can also run outside the checkout.

All writable fixtures/evidence stay in .build/host-negative-checks. No SDK
installation, authority, credentials, ledgers or live transports are involved.
An actual old Python interpreter is not supplied by these tests.
"""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


REPO_ROOT = Path(__file__).resolve().parents[1]
BUILD = REPO_ROOT / ".build"
FIXTURE_ROOT = BUILD / "host-negative-checks"
PYTHON = BUILD / "runtime-venv" / "Scripts" / "python.exe"
WHEEL = BUILD / "private-host-wheel" / "fabric_delivery_core-0.1.0-py3-none-any.whl"
SDK_WHEELHOUSE = BUILD / "private-host-sdk-wheels"
INSTALL = REPO_ROOT / "scripts" / "install-private-agent-host.ps1"
START = REPO_ROOT / "scripts" / "start-private-agent-host.ps1"
INSTALL_REFUSED = "INSTALL_REFUSED_NO_INSTALLATION_CREATED"
INSTALL_INCOMPLETE = "INSTALL_INCOMPLETE_RECONCILE_PRIVATELY_USE_NEW_PATH"
START_REFUSED = "START_REFUSED_OR_CLOSED_FAILURE_NO_RETRY"
HOST_FAILED = "HOST_CLOSED_FAILURE_RECONCILE_PRIVATELY_NO_RETRY"


class PrivateHostScriptNegativeTests(unittest.TestCase):
    """Eight bounded negative cases; missing prerequisites are errors, not skips."""

    @classmethod
    def setUpClass(cls) -> None:
        if os.name != "nt" or REPO_ROOT.drive.upper() != "D:":
            raise RuntimeError("These authorized local script checks require Windows D:")
        cls.pwsh = shutil.which("pwsh")
        if not cls.pwsh:
            raise RuntimeError("An existing pwsh executable is required")
        for file in (PYTHON, WHEEL, INSTALL, START):
            if not file.is_file():
                raise RuntimeError("A supplied local script/Python/wheel is missing")
        if not SDK_WHEELHOUSE.is_dir():
            raise RuntimeError("The approved local SDK wheelhouse is missing")
        # Never adopt a pre-existing linked fixture root.
        if FIXTURE_ROOT.is_symlink() or FIXTURE_ROOT.is_junction():
            raise RuntimeError("Fixture root must not be a link")
        FIXTURE_ROOT.mkdir(exist_ok=True)
        if FIXTURE_ROOT.resolve() != FIXTURE_ROOT:
            raise RuntimeError("Fixture root must resolve to the explicitly owned path")

    def setUp(self) -> None:
        self.work = Path(tempfile.mkdtemp(prefix="case-", dir=FIXTURE_ROOT))
        self.addCleanup(self._cleanup_fixture)
        self.temp = self.work / "temp"
        self.temp.mkdir()
        self.target = self.work / "new-install"
        self.config = self.work / "invalid-config.json"
        self.config.write_text('{"private-negative-canary": true}', encoding="utf-8")
        self.env = os.environ.copy()
        for name in tuple(self.env):
            upper = name.upper()
            if upper.startswith(("PIP_", "PYTHON", "AZURE_", "OPENAI_", "FOUNDRY_")):
                self.env.pop(name)
            elif upper in ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "NO_PROXY"):
                self.env.pop(name)
        self.env.update({
            "TEMP": str(self.temp), "TMP": str(self.temp),
            "PIP_CONFIG_FILE": "NUL", "PIP_NO_INDEX": "1",
            "PIP_NO_CACHE_DIR": "1", "PIP_DISABLE_PIP_VERSION_CHECK": "1",
            "PIP_CACHE_DIR": str(self.work / "pip-cache"),
            "PYTHONDONTWRITEBYTECODE": "1", "PYTHONNOUSERSITE": "1",
        })
        result = self._run(
            [self.pwsh, "-NoLogo", "-NoProfile", "-NonInteractive", "-Command",
             f"(Get-FileHash -LiteralPath '{WHEEL}' -Algorithm SHA256).Hash"],
        )
        if result.returncode != 0:
            self.fail("Get-FileHash must succeed for the actual local wheel")
        self.digest = result.stdout.strip().lower()
        self.assertEqual(self.digest, hashlib.sha256(WHEEL.read_bytes()).hexdigest())

    def _cleanup_fixture(self) -> None:
        """Delete only this explicitly resolved fresh child, never a build root."""
        if self.work.parent != FIXTURE_ROOT or self.work.resolve() != self.work:
            raise RuntimeError("Refusing cleanup outside the owned fixture child")
        shutil.rmtree(self.work)

    def _run(self, argv: list[str | Path]) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [str(arg) for arg in argv], cwd=self.work, env=self.env,
            capture_output=True, text=True, timeout=180, shell=False,
        )

    def _script(self, script: Path, parameters: dict[str, str | Path]):
        argv = [self.pwsh, "-NoLogo", "-NoProfile", "-NonInteractive",
                "-File", str(script)]
        for key, value in parameters.items():
            argv.extend([f"-{key}", str(value)])
        return self._run(argv)

    def _install(self, **overrides):
        parameters = {
            "PythonExecutable": PYTHON, "WheelPath": WHEEL,
            "ExpectedSha256": self.digest, "SdkWheelhousePath": SDK_WHEELHOUSE,
            "Destination": self.target,
        }
        parameters.update(overrides)
        return self._script(INSTALL, parameters)

    def _start(self, **overrides):
        parameters = {"InstallationPath": self.target, "ConfigPath": self.config}
        parameters.update(overrides)
        return self._script(START, parameters)

    def _closed(self, result, message: str) -> None:
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout.strip(), message)
        self.assertEqual(result.stderr, "")
        self.assertNotIn(str(self.work), result.stdout)
        self.assertNotIn("private-negative-canary", result.stdout)

    def _snapshot(self, path: Path) -> dict[str, tuple[str, int, str]]:
        """Compare membership and file bytes/timestamps, including markers.

        PowerShell itself creates/removes transient files in the designated D:
        TEMP directory. Directory mtimes therefore are not installation effects;
        still check directory membership and every remaining file.
        """
        return {
            str(item.relative_to(path)): (
                "file" if item.is_file() else "directory",
                item.stat().st_mtime_ns if item.is_file() else 0,
                hashlib.sha256(item.read_bytes()).hexdigest() if item.is_file() else "",
            )
            for item in sorted(path.rglob("*"))
        }

    def test_wrong_wheel_hash_has_no_destination_effect(self) -> None:
        """A syntactically valid wrong hash fails before any target creation."""
        wrong = ("0" if self.digest[0] != "0" else "1") + self.digest[1:]
        before = self._snapshot(self.work)
        self._closed(self._install(ExpectedSha256=wrong), INSTALL_REFUSED)
        self.assertFalse(self.target.exists())
        self.assertEqual(before, self._snapshot(self.work))

    def test_existing_destination_preserves_sentinel(self) -> None:
        """An existing destination is not overwritten, repaired or adopted."""
        self.target.mkdir()
        (self.target / "sentinel").write_bytes(b"do-not-adopt")
        before = self._snapshot(self.work)
        self._closed(self._install(), INSTALL_REFUSED)
        self.assertEqual(before, self._snapshot(self.work))

    def test_root_and_unc_paths_are_lexically_rejected_before_io(self) -> None:
        """Check guard order before passing UNC strings; never stat the UNC path."""
        for script in (INSTALL, START):
            source = script.read_text(encoding="utf-8")
            guard = source.split("function Get-OrdinaryLocalPath", 1)[1].split(
                "function ConvertTo-NativeArgument", 1,
            )[0]
            # These exact early guards must precede DriveInfo and all path I/O.
            path_guard = guard.index("$Value -notmatch '^[A-Za-z]:\\\\'")
            path_refusal = guard.index("{ throw 'path' }")
            root_guard = guard.index("{ throw 'root' }")
            drive_probe = guard.index("[IO.DriveInfo]::new")
            first_stat = guard.index("Test-Path -LiteralPath")
            self.assertLess(path_guard, guard.index("[IO.Path]::GetFullPath"))
            self.assertLess(path_refusal, guard.index("[IO.Path]::GetFullPath"))
            self.assertLess(root_guard, drive_probe)
            self.assertLess(drive_probe, first_stat)
        before = self._snapshot(self.work)
        for value in ("D:\\", "\\\\host-negative-invalid\\unreachable\\fixture"):
            for field in ("PythonExecutable", "WheelPath", "SdkWheelhousePath",
                          "Destination"):
                with self.subTest(script="install", field=field, kind=value[:2]):
                    self._closed(self._install(**{field: value}), INSTALL_REFUSED)
            self.target.mkdir(exist_ok=True)
            for field in ("InstallationPath", "ConfigPath"):
                with self.subTest(script="start", field=field, kind=value[:2]):
                    self._closed(self._start(**{field: value}), START_REFUSED)
        self.target.rmdir()
        self.assertEqual(before, self._snapshot(self.work))

    def test_local_reparse_ancestor_refuses_without_touching_target(self) -> None:
        """Use a junction only between fresh owned D: directories, never a share."""
        ordinary = self.work / "ordinary"
        ordinary.mkdir()
        sentinel = ordinary / "sentinel"
        sentinel.write_bytes(b"junction-target-must-remain-unchanged")
        junction = self.work / "junction"
        result = self._run([
            self.pwsh, "-NoLogo", "-NoProfile", "-NonInteractive", "-Command",
            f"New-Item -ItemType Junction -Path '{junction}' -Target '{ordinary}'"
            " | Out-Null",
        ])
        self.assertEqual(result.returncode, 0)
        self.assertTrue(junction.is_junction())
        try:
            before = self._snapshot(ordinary)
            self._closed(
                self._install(Destination=junction / "new-install"), INSTALL_REFUSED,
            )
            self._closed(self._start(InstallationPath=junction), START_REFUSED)
            self.assertEqual(before, self._snapshot(ordinary))
        finally:
            # Remove only the link itself; never recursively clean its target.
            junction.rmdir()

    def test_incomplete_wheelhouse_retains_failure_and_refuses_adoption(self) -> None:
        """Real venv/core-only pip install reaches missing SDK metadata offline."""
        wheelhouse = self.work / "core-only-wheels"
        wheelhouse.mkdir()
        shutil.copyfile(WHEEL, wheelhouse / WHEEL.name)
        self._closed(self._install(SdkWheelhousePath=wheelhouse), INSTALL_INCOMPLETE)
        self.assertTrue((self.target / ".installation-incomplete").is_file())
        self.assertFalse((self.target / ".installation-complete").exists())
        self.assertTrue((self.target / "venv" / "Scripts" / "python.exe").is_file())
        before = self._snapshot(self.target)
        self._closed(self._install(SdkWheelhousePath=wheelhouse), INSTALL_REFUSED)
        self._closed(self._start(), START_REFUSED)
        self.assertEqual(before, self._snapshot(self.target))

    def test_unsafe_startup_arguments_are_closed_without_injection(self) -> None:
        """Reject mode/request values before path use; shell payload stays inert."""
        canary = self.work / "injection-canary"
        payload = f"x; New-Item -ItemType File -Path '{canary}'"
        before = self._snapshot(self.work)
        for parameters in (
            {"Mode": payload}, {"Mode": "preflight"}, {"Request": "unexpected"},
            {"Mode": "RunOne", "Request": payload},
            {"Mode": "RunOne", "Request": "--help"},
            {"Mode": "RunOne", "Request": ""},
        ):
            with self.subTest(parameters=list(parameters)):
                self._closed(self._start(**parameters), START_REFUSED)
        self.assertFalse(canary.exists())
        self.assertEqual(before, self._snapshot(self.work))

    def test_missing_installation_and_unsafe_or_missing_config_are_closed(self) -> None:
        """No installation, no completion, and bad config paths confer no authority."""
        self._closed(self._start(), START_REFUSED)
        self.target.mkdir()
        before = self._snapshot(self.work)
        for config in (self.config, self.work / "missing.json",
                       str(self.config) + ":stream", str(self.config) + '"'):
            with self.subTest(config_kind=Path(str(config)).name):
                self._closed(self._start(ConfigPath=config), START_REFUSED)
        self.assertEqual(before, self._snapshot(self.work))

    def test_real_console_preflight_failure_is_sanitized_and_read_only(self) -> None:
        """Real core launcher, no SDK/config authority; preflight never runs a worker."""
        self.target.mkdir()
        venv = self.target / "venv"
        created = self._run([PYTHON, "-I", "-B", "-m", "venv", venv])
        self.assertEqual(created.returncode, 0, "Disposable local venv creation failed")
        python = venv / "Scripts" / "python.exe"
        installed = self._run([
            python, "-I", "-B", "-m", "pip", "install", "--no-index", "--no-deps",
            "--no-cache-dir", "--disable-pip-version-check", "--no-input", WHEEL,
        ])
        self.assertEqual(installed.returncode, 0, "Offline core-only install failed")
        agent = venv / "Scripts" / "fabric-delivery-agent.exe"
        self.assertTrue(agent.is_file())
        # Explicit synthetic marker for this independently assembled negative
        # fixture, not an adopted installer failure or a claim of valid SDK setup.
        (self.target / ".installation-complete").touch()
        # Shell metacharacters are legal filename bytes here and must remain argv,
        # not a shell program. The existing JSON is deliberately invalid.
        config = self.work / "private-negative-canary;echo injected.json"
        config.write_bytes(self.config.read_bytes())
        before = self._snapshot(self.work)
        direct = self._run([agent, "preflight", "--config", config])
        self.assertEqual(direct.returncode, 2)
        report = json.loads(direct.stdout)
        self.assertEqual(report["scope"], "offline_only")
        self.assertIs(report["execution_enabled"], False)
        self.assertEqual(report["live_execution"], "unsupported")
        self.assertIs(report["offline_checks_passed"], False)
        self.assertTrue(report["live_blockers"])
        self._closed(self._start(ConfigPath=config), HOST_FAILED)
        self.assertEqual(before, self._snapshot(self.work))


if __name__ == "__main__":
    unittest.main()
