"""Explicit installed-wheel regression; no downloads or live activation."""

from __future__ import annotations

import argparse
import base64
from contextlib import ExitStack
import csv
import hashlib
import importlib
from importlib.metadata import distributions, distribution
import io
import ipaddress
import json
import os
from pathlib import Path
import re
import socket
import stat
import subprocess
import sys
import unittest
from unittest.mock import patch
import zipfile

PINS = {
    "agent-framework-core": "1.26.0", "agent-framework-openai": "1.18.2",
    "azure-identity": "1.25.3", "openai": "3.57.0", "httpx2": "2.16.2",
    "webauthn": "3.0.1", "pyjwt": "2.15.1", "cryptography": "50.0.2",
    "cbor2": "6.3.0", "pyopenssl": "26.4.0", "pyasn1": "0.6.5",
    "pyasn1-modules": "0.4.2", "cffi": "2.1.1", "pycparser": "3.12",
}


class VerificationDenied(ValueError):
    """Closed local-input refusal; no supplied content is echoed."""


def require(condition: bool, reason: str) -> None:
    if not condition:
        raise VerificationDenied(reason)


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def ordinary(path: Path, *, new: bool = False, tool: bool = False) -> Path:
    require(path.is_absolute() and path != Path(path.anchor), "verification_path_denied")
    require(not any(part in (".", "..") for part in path.parts), "verification_path_denied")
    require(not path.drive.startswith("\\") and ":" not in path.name, "verification_path_denied")
    require(tool or path.drive.upper() == "D:", "verification_path_denied")
    if os.name == "nt":
        import ctypes
        require(ctypes.windll.kernel32.GetDriveTypeW(path.anchor) == 3, "verification_path_denied")
    for entry in reversed((path, *path.parents)):
        if entry == path and new:
            require(not entry.exists(), "verification_evidence_exists")
            continue
        try:
            info = entry.lstat()
        except (FileNotFoundError, PermissionError):
            raise VerificationDenied("verification_path_denied") from None
        require(not stat.S_ISLNK(info.st_mode), "verification_path_denied")
        require(not getattr(info, "st_file_attributes", 0) & 1024, "verification_path_denied")
    return path


def wheel_bytes(wheel: Path, expected: str) -> dict[str, bytes]:
    require(re.fullmatch(r"[a-f0-9]{64}", expected) is not None, "verification_hash_denied")
    require(wheel.stat().st_size <= 32 * 1024 * 1024, "verification_wheel_denied")
    require(digest(wheel.read_bytes()) == expected, "verification_hash_denied")
    try:
        with zipfile.ZipFile(wheel) as archive:
            entries = archive.infolist()
            names = [entry.filename for entry in entries]
            require(len(names) == len(set(names)) and 1 <= len(names) <= 1000, "verification_wheel_denied")
            require(all(0 <= entry.file_size <= 8 * 1024 * 1024 for entry in entries), "verification_wheel_denied")
            require(sum(entry.file_size for entry in entries) <= 16 * 1024 * 1024, "verification_wheel_denied")
            require(all(
                not name.startswith(("/", "\\")) and "\\" not in name
                and ":" not in name and all(part not in ("", ".", "..") for part in name.split("/"))
                for name in names
            ), "verification_wheel_denied")
            records = [name for name in names if name.endswith(".dist-info/RECORD")]
            require(len(records) == 1, "verification_wheel_denied")
            files = {name: archive.read(name) for name in names}
            rows = list(csv.reader(io.StringIO(files[records[0]].decode("utf-8"))))
            require(all(len(row) == 3 for row in rows), "verification_wheel_denied")
            require(len(rows) == len(files) and {row[0] for row in rows} == set(files), "verification_wheel_denied")
            for name, checksum, size in rows:
                if name == records[0]:
                    require(checksum == size == "", "verification_wheel_denied")
                else:
                    encoded = base64.urlsafe_b64encode(hashlib.sha256(files[name]).digest()).rstrip(b"=").decode()
                    require(checksum == "sha256=" + encoded and size == str(len(files[name])), "verification_wheel_denied")
            return files
    except (zipfile.BadZipFile, UnicodeError, csv.Error):
        raise VerificationDenied("verification_wheel_denied") from None


def run(checkout: Path, commit: str, wheel: Path, expected: str, evidence: Path, node: Path) -> int:
    require(os.name == "nt" and sys.prefix != sys.base_prefix, "verification_environment_denied")
    checkout, wheel = ordinary(checkout), ordinary(wheel)
    ordinary(evidence, new=True)
    ordinary(node, tool=True)
    install = ordinary(Path(sys.prefix))
    require(node.is_file() and re.fullmatch(r"[a-f0-9]{40}", commit) is not None, "verification_input_denied")
    require(Path(__file__).resolve() == checkout / "scripts" / "verify_offline_release.py", "verification_harness_denied")
    result = subprocess.run(
        ["git", "-C", str(checkout), "rev-parse", "HEAD"], check=True,
        capture_output=True, text=True, timeout=30,
    )
    require(result.stdout.strip() == commit, "verification_commit_denied")
    status = subprocess.run(
        ["git", "-C", str(checkout), "status", "--porcelain"], check=True,
        capture_output=True, text=True, timeout=30,
    )
    require(not status.stdout.strip(), "verification_checkout_dirty")
    files = wheel_bytes(wheel, expected)
    sources = {path.relative_to(checkout / "src").as_posix(): path for path in (checkout / "src").rglob("*.py")}
    require({name for name in files if name.endswith(".py")} == set(sources), "verification_source_denied")
    installed = distribution("fabric-delivery-core")
    source_hashes = {}
    for name, path in sources.items():
        target = ordinary(Path(installed.locate_file(name)))
        require(target.is_relative_to(install), "verification_install_denied")
        require(ordinary(path).read_bytes() == files[name] == target.read_bytes(), "verification_source_denied")
        source_hashes[name] = digest(files[name])
    pins = {dist.metadata["Name"].lower().replace("_", "-"): dist.version for dist in distributions()}
    required_pins = dict(PINS)
    if sys.version_info < (3, 13):
        required_pins["typing-extensions"] = "4.15.0"
    require(all(pins.get(name) == value for name, value in required_pins.items()), "verification_dependency_denied")
    fixtures = checkout / ".build"
    require(digest(ordinary(fixtures / "private-host-wheel" / wheel.name).read_bytes()) == expected, "verification_fixture_denied")
    require(ordinary(fixtures / "runtime-venv" / "Scripts" / "python.exe").is_file(), "verification_fixture_denied")
    cached = list(ordinary(fixtures / "private-host-sdk-wheels").iterdir())
    require(1 <= len(cached) <= 200 and all(
        ordinary(path).is_file() and path.suffix == ".whl" for path in cached
    ), "verification_fixture_denied")
    packages = sorted({name.split("/", 1)[0] for name in sources})
    roots = {name: Path(importlib.import_module(name).__file__).resolve().parent for name in packages}
    require(all(path.is_relative_to(install) for path in roots.values()), "verification_install_denied")
    test_paths = sorted((checkout / "tests").glob("*.py"))
    tests_before = {path.name: digest(ordinary(path).read_bytes()) for path in test_paths}
    harness_before = digest(Path(__file__).read_bytes())
    node_before = digest(node.read_bytes())
    keep = {
        name: value for name, value in os.environ.items()
        if name.upper() in {"SYSTEMROOT", "WINDIR", "PATH", "PATHEXT", "COMSPEC", "OS", "PROCESSOR_ARCHITECTURE", "NUMBER_OF_PROCESSORS"}
    }
    require(keep.get("OS") == "Windows_NT", "verification_environment_denied")
    evidence.mkdir()
    temp = evidence / "temp"
    temp.mkdir()
    os.environ.clear()
    os.environ.update(keep)
    os.environ.update({
        "TEMP": str(temp), "TMP": str(temp), "PYTHONDONTWRITEBYTECODE": "1",
        "ENROLLMENT_NODE_EXE": str(node), "PYTHONPATH": str(checkout / "tests"),
        "CI": "true", "DO_NOT_TRACK": "1", "OPENSPEC_TELEMETRY": "0",
    })
    os.chdir(install)
    sys.path.insert(0, str(checkout / "tests"))
    require(all("src" not in Path(path).resolve().parts for path in sys.path if path), "verification_install_denied")
    original_connect, original_connect_ex, original_dns = socket.socket.connect, socket.socket.connect_ex, socket.getaddrinfo
    counts = {"loopback_connect": 0, "loopback_dns": 0, "blocked_connect": 0, "blocked_dns": 0}

    def connect(method, sock, address):
        try:
            local = isinstance(address, tuple) and ipaddress.ip_address(address[0]).is_loopback
        except ValueError:
            local = False
        if not local:
            counts["blocked_connect"] += 1
            raise AssertionError("Non-loopback network forbidden")
        counts["loopback_connect"] += 1
        return method(sock, address)

    def dns(host, *args, **kwargs):
        if host not in (None, "localhost", "127.0.0.1", "::1", b"localhost", b"127.0.0.1", b"::1"):
            counts["blocked_dns"] += 1
            raise AssertionError("Non-loopback DNS forbidden")
        counts["loopback_dns"] += 1
        return original_dns(host, *args, **kwargs)

    with (evidence / "tests.log").open("x", encoding="utf-8") as log:
        with ExitStack() as stack:
            stack.enter_context(patch.object(socket.socket, "connect", lambda sock, address: connect(original_connect, sock, address)))
            stack.enter_context(patch.object(socket.socket, "connect_ex", lambda sock, address: connect(original_connect_ex, sock, address)))
            stack.enter_context(patch("socket.getaddrinfo", side_effect=dns))
            suite = unittest.defaultTestLoader.discover(str(checkout / "tests"), pattern="test_*.py")
            outcome = unittest.TextTestRunner(stream=log, verbosity=2).run(suite)
    after = {name: digest(Path(installed.locate_file(name)).read_bytes()) for name in sources}
    unchanged = (
        after == source_hashes
        and source_hashes == {name: digest(path.read_bytes()) for name, path in sources.items()}
        and tests_before == {path.name: digest(path.read_bytes()) for path in test_paths}
        and harness_before == digest(Path(__file__).read_bytes())
        and node_before == digest(node.read_bytes())
    )
    paths_match = all(
        Path(module.__file__).resolve().is_relative_to(install)
        for name, module in tuple(sys.modules.items())
        if any(name == package or name.startswith(package + ".") for package in packages)
    )
    passed = outcome.wasSuccessful() and not outcome.skipped and unchanged and paths_match
    report = {
        "commit": commit, "wheel_sha256": expected, "tests": outcome.testsRun,
        "failures": len(outcome.failures), "errors": len(outcome.errors), "skips": len(outcome.skipped),
        "python_files": len(sources), "record_entries": len(files), "source_sha256": source_hashes,
        "test_sha256": tests_before, "bytes_unchanged": unchanged, "installed_paths_match": paths_match,
        "installed_distributions": pins, "network_guard_counts": counts,
        "harness_sha256": harness_before, "node_sha256": node_before,
        "log_sha256": digest((evidence / "tests.log").read_bytes()),
        "status": "offline_pass_not_live_acceptance" if passed else "offline_failure",
        "unknown": ["host_isolation", "child_aggregate_effects", "policy_key_identity_provenance", "human_approval", "live_deployment"],
        "boundaries": "parent outbound guards permit loopback IPC; tests intentionally exercise synthetic grant/model APIs; some children and Node/scripts use frozen source assets",
    }
    with (evidence / "results.json").open("x", encoding="utf-8") as output:
        json.dump(report, output, indent=2, sort_keys=True, allow_nan=False)
        output.write("\n")
    print(json.dumps({key: report[key] for key in ("status", "tests", "failures", "errors", "skips")}))
    return 0 if passed else 1


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkout", type=Path, required=True)
    parser.add_argument("--commit", required=True)
    parser.add_argument("--wheel", type=Path, required=True)
    parser.add_argument("--sha256", required=True)
    parser.add_argument("--evidence-directory", type=Path, required=True)
    parser.add_argument("--node-executable", type=Path, required=True)
    args = parser.parse_args()
    try:
        return run(args.checkout, args.commit, args.wheel, args.sha256, args.evidence_directory, args.node_executable)
    except VerificationDenied as exc:
        print(json.dumps({"status": "verification_refused", "reason": str(exc)}))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
