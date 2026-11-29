"""Read-only local runtime checks, never authentication or execution readiness."""

from __future__ import annotations

from dataclasses import dataclass
import json
import os
from pathlib import Path, PureWindowsPath
import re
import stat

from .agent_runtime import AgentRuntimeConfig, RuntimeDenied, runtime_worker_digest
from .authorization import _canonical
from .foundry_adapter import _check_versions
from .preflight import OfflineCheck, OfflineReport, _invalid_constant, _unique


_MAX_INPUT_BYTES = 1_048_576
_LIVE_BLOCKERS = (
    "actual_managed_identity_and_model_authentication_unproved",
    "current_input_policy_native_claim_and_freshness_unproved",
    "private_host_and_acl_unproved",
    "ledger_scheduling_and_usage_joining_unproved",
    "sdk_origin_and_supply_chain_unproved",
    "unloaded_expertise_unproved",
)
_OUTCOMES = {
    "config": frozenset({
        ("ready", "runtime_config_schema_only"),
        ("missing", "runtime_config_unreadable"),
        ("incompatible", "runtime_config_invalid"),
        ("incompatible", "runtime_config_path_unsupported"),
    }),
    "sdk": frozenset({
        ("ready", "runtime_sdk_exact_metadata_only"),
        ("missing", "runtime_sdk_unavailable"),
        ("incompatible", "runtime_sdk_version_mismatch"),
        ("incompatible", "runtime_sdk_metadata_unusable"),
    }),
    "worker_snapshot": frozenset({
        ("ready", "runtime_worker_bytes_readable_only"),
        ("missing", "runtime_worker_snapshot_unreadable"),
        ("unknown", "runtime_config_context_unavailable"),
    }),
}
_WINDOWS_DEVICE = re.compile(
    r"(?:CON|PRN|AUX|NUL|CLOCK\$|CONIN\$|CONOUT\$|COM[1-9¹²³]|LPT[1-9¹²³])"
    r"(?:\.|$)", re.IGNORECASE,
)


@dataclass(frozen=True)
class RuntimePreflightReport(OfflineReport):
    """Same offline JSON shape, with closed runtime checks and live blockers."""

    def __post_init__(self) -> None:
        if (
            type(self.checks) is not tuple
            or len(self.checks) != len(_OUTCOMES)
            or any(
                type(check) is not OfflineCheck
                or any(type(value) is not str for value in (
                    check.name, check.status, check.reason,
                ))
                or check.name != name
                or (check.status, check.reason) not in _OUTCOMES[name]
                for name, check in zip(_OUTCOMES, self.checks)
            )
        ):
            raise ValueError("unsupported runtime preflight checks")

    def to_json(self) -> str:
        # Retain the existing schema and execution-disabled semantics. Its
        # fixed general-purpose blockers are not this runtime's proof boundary.
        data = json.loads(super().to_json())
        data["live_blockers"] = _LIVE_BLOCKERS
        return _canonical(data)


class _UnsupportedPath(ValueError):
    pass


def _local_drive(path: Path) -> bool:
    """Reject mapped/network and unknown Windows volumes without contacting them."""
    if os.name != "nt":
        return True
    import ctypes

    get_drive_type = ctypes.WinDLL("kernel32", use_last_error=True).GetDriveTypeW
    get_drive_type.argtypes = (ctypes.c_wchar_p,)
    get_drive_type.restype = ctypes.c_uint
    # Removable, fixed and local optical volumes only; remote/unknown denied.
    return get_drive_type(path.anchor) in (2, 3, 5)


def _ordinary_path(value: str | Path) -> tuple[Path, os.stat_result]:
    if not isinstance(value, (str, Path)):
        raise _UnsupportedPath()
    raw = str(value)
    windows = PureWindowsPath(raw)
    if (
        not raw or raw.startswith(("\\\\", "//"))
        or (windows.drive and not re.fullmatch(r"[A-Za-z]:", windows.drive))
        or (windows.drive and not windows.root)
        or (os.name == "nt" and windows.root and not windows.drive)
    ):
        raise _UnsupportedPath()
    for part in windows.parts:
        if part == windows.anchor:
            continue
        if (
            part in (".", "..") or part.endswith((" ", "."))
            or any(ord(char) < 32 or char in '<>:"|?*' for char in part)
            or _WINDOWS_DEVICE.match(part.split(".", 1)[0].rstrip(" "))
        ):
            raise _UnsupportedPath()
    path = Path(raw).absolute()  # Deliberately do not resolve links.
    if not _local_drive(path):
        raise _UnsupportedPath()
    # Check every ancestor: directory junctions are not ordinary local paths.
    for candidate in (*reversed(path.parents), path):
        record = candidate.lstat()
        if (
            stat.S_ISLNK(record.st_mode)
            or getattr(record, "st_file_attributes", 0) & 0x400
            or not (
                stat.S_ISREG(record.st_mode) if candidate == path
                else stat.S_ISDIR(record.st_mode)
            )
        ):
            raise _UnsupportedPath()
    return path, record


def _read_config(value: str | Path) -> str:
    """Bound the read and verify the ordinary-file descriptor, with no writes.

    Host ACLs and protection against hostile ancestor replacement remain host
    prerequisites, not a Python path-validation security-isolation claim.
    """
    path, before = _ordinary_path(value)
    flags = os.O_RDONLY | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0)
    descriptor = os.open(path, flags)
    try:
        with os.fdopen(descriptor, "rb") as stream:
            descriptor = None
            opened = os.fstat(stream.fileno())
            if (
                not stat.S_ISREG(opened.st_mode)
                or (opened.st_dev, opened.st_ino) != (before.st_dev, before.st_ino)
            ):
                raise _UnsupportedPath()
            data = stream.read(_MAX_INPUT_BYTES + 1)
            _, after = _ordinary_path(path)
            if (
                (after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns)
                != (opened.st_dev, opened.st_ino, opened.st_size, opened.st_mtime_ns)
            ):
                raise _UnsupportedPath()
    finally:
        if descriptor is not None:
            os.close(descriptor)
    if len(data) > _MAX_INPUT_BYTES:
        raise ValueError("runtime configuration too large")
    return data.decode("utf-8", errors="strict")


def preflight_runtime(config_path: str | Path) -> OfflineReport:
    """Check one ordinary local config, exact SDK metadata and worker readability.

    Reads at most 1 MiB plus one overflow byte from the supplied file. No SDK
    factory, credential, client, process, callback, model or ledger is invoked.
    Metadata and worker hashing do not prove code execution, SDK origin, current
    policy, native authorization, host ACLs or live identity authentication.
    """
    config = None
    try:
        text = _read_config(config_path)
        # Reuse strict offline JSON hooks; the runtime parser then owns all
        # required/unknown keys and configuration field/type validation.
        json.loads(text, object_pairs_hook=_unique, parse_constant=_invalid_constant)
        config = AgentRuntimeConfig.from_json(text)
    except _UnsupportedPath:
        config_check = OfflineCheck(
            "config", "incompatible", "runtime_config_path_unsupported",
        )
    except OSError:
        config_check = OfflineCheck("config", "missing", "runtime_config_unreadable")
    except (ValueError, TypeError, RecursionError, OverflowError):
        config_check = OfflineCheck("config", "incompatible", "runtime_config_invalid")
    else:
        config_check = OfflineCheck("config", "ready", "runtime_config_schema_only")

    try:
        _check_versions()
    except RuntimeDenied as exc:
        if exc.reason == "runtime_sdk_unavailable":
            sdk_check = OfflineCheck("sdk", "missing", "runtime_sdk_unavailable")
        elif exc.reason == "runtime_sdk_version_mismatch":
            sdk_check = OfflineCheck("sdk", "incompatible", "runtime_sdk_version_mismatch")
        else:
            sdk_check = OfflineCheck("sdk", "incompatible", "runtime_sdk_metadata_unusable")
    except Exception:
        sdk_check = OfflineCheck("sdk", "incompatible", "runtime_sdk_metadata_unusable")
    else:
        sdk_check = OfflineCheck("sdk", "ready", "runtime_sdk_exact_metadata_only")

    if config is None:
        worker_check = OfflineCheck(
            "worker_snapshot", "unknown", "runtime_config_context_unavailable",
        )
    else:
        try:
            runtime_worker_digest(config)  # Never retain or emit the private digest.
        except Exception:
            worker_check = OfflineCheck(
                "worker_snapshot", "missing", "runtime_worker_snapshot_unreadable",
            )
        else:
            worker_check = OfflineCheck(
                "worker_snapshot", "ready", "runtime_worker_bytes_readable_only",
            )
    return RuntimePreflightReport((config_check, sdk_check, worker_check))
