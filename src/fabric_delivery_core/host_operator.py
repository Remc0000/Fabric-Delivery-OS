"""Separate sanitized private-host CLI. Importing it never activates a worker."""

from __future__ import annotations

import argparse
from dataclasses import asdict, dataclass
from pathlib import Path

from .agent_host import (
    AgentHostConfig, AgentHostDenied, _path, _validate_files,
    framework_snapshot_digest, run_private_analysis_once,
)
from .agent_runtime import RuntimeDenied, runtime_worker_digest
from .authorization import _canonical
from .foundry_adapter import _check_versions
from .preflight import OfflineCheck
from .runtime_preflight import _read_config


_LIVE_BLOCKERS = (
    "native_ready_record_and_approval_provenance_unproved",
    "private_host_iam_acl_and_durable_storage_unproved",
    "current_input_and_policy_provenance_unproved",
    "actual_managed_identity_and_model_authentication_unproved",
    "sdk_origin_and_supply_chain_unproved",
    "provider_cancellation_and_recovery_unproved",
)


@dataclass(frozen=True)
class HostPreflightReport:
    """Closed local-only report. Passing metadata is not live authority."""

    checks: tuple[OfflineCheck, ...]

    @property
    def offline_checks_passed(self) -> bool:
        return all(check.status == "ready" for check in self.checks)

    @property
    def exit_code(self) -> int:
        return 3 if self.offline_checks_passed else 2

    def to_json(self) -> str:
        return _canonical({
            "schema_version": 1, "scope": "offline_only",
            "offline_checks_passed": self.offline_checks_passed,
            "execution_enabled": False, "live_execution": "unsupported",
            "live_blockers": _LIVE_BLOCKERS,
            "checks": [asdict(check) for check in self.checks],
        })


def _config(config_path: str | Path) -> AgentHostConfig:
    _path(config_path)
    return AgentHostConfig.from_json(_read_config(config_path))


def preflight_host(config_path: str | Path) -> HostPreflightReport:
    """Read only config, SDK metadata, fixed file headers/schemas and code bytes.

    Never instantiate stores, credentials, SDK clients, processes or requests.
    No installation state is initialized or changed. The caller must supply
    an already prepared protected four-file installation.
    """
    config = None
    try:
        config = _config(config_path)
    except Exception:
        config_check = OfflineCheck("config", "incompatible", "host_config_invalid")
    else:
        config_check = OfflineCheck("config", "ready", "host_config_schema_only")
    try:
        _check_versions()
    except RuntimeDenied as exc:
        reason = exc.reason if exc.reason in (
            "runtime_sdk_unavailable", "runtime_sdk_version_mismatch",
        ) else "runtime_sdk_metadata_unusable"
        sdk_check = OfflineCheck("sdk", "incompatible", reason)
    except Exception:
        sdk_check = OfflineCheck("sdk", "incompatible", "runtime_sdk_metadata_unusable")
    else:
        sdk_check = OfflineCheck("sdk", "ready", "runtime_sdk_exact_metadata_only")
    if config is None:
        files_check = OfflineCheck("files", "unknown", "host_config_context_unavailable")
    else:
        try:
            _validate_files(config)
        except Exception:
            files_check = OfflineCheck("files", "incompatible", "host_files_unsupported")
        else:
            files_check = OfflineCheck("files", "ready", "host_existing_files_schema_only")
    try:
        framework_snapshot_digest()
        if config is not None:
            runtime_worker_digest(config.runtime)
    except Exception:
        framework_check = OfflineCheck(
            "framework_snapshot", "missing", "host_framework_snapshot_unreadable",
        )
    else:
        framework_check = OfflineCheck(
            "framework_snapshot", "ready", "host_framework_bytes_readable_only",
        )
    return HostPreflightReport((config_check, sdk_check, files_check, framework_check))


class _ArgumentDenied(Exception):
    pass


class _Parser(argparse.ArgumentParser):
    def error(self, message: str) -> None:
        # argparse's default error embeds user input. Never echo private args.
        raise _ArgumentDenied()


def main(argv: list[str] | None = None) -> int:
    """Explicit one-shot operator. Public output never includes private details."""
    parser = _Parser(prog="fabric-delivery-agent", allow_abbrev=False)
    commands = parser.add_subparsers(dest="command", required=True, parser_class=_Parser)
    commands.add_parser("framework-digest", allow_abbrev=False)
    preflight = commands.add_parser("preflight", allow_abbrev=False)
    preflight.add_argument("--config", required=True)
    run = commands.add_parser("run-one", allow_abbrev=False)
    run.add_argument("--config", required=True)
    run.add_argument("--request", required=True)
    try:
        args = parser.parse_args(argv)
        if args.command == "framework-digest":
            print(_canonical({
                "schema_version": 1, "framework_digest": framework_snapshot_digest(),
            }))
            return 0
        if args.command == "preflight":
            report = preflight_host(args.config)
            print(report.to_json())
            return report.exit_code
        config = _config(args.config)
        result = run_private_analysis_once(config, args.request)
        # Do not emit paths, IDs, digests, text, usage, endpoint or model metadata.
        if result.status != "succeeded":
            raise AgentHostDenied("host_completion_ambiguous")
        print(_canonical({
            "schema_version": 1, "status": "succeeded",
            "untrusted_proposal": True, "requires_human_approval": True,
        }))
        return 0
    except _ArgumentDenied:
        reason = "host_arguments_invalid"
    except AgentHostDenied as exc:
        reason = exc.reason
    except KeyboardInterrupt:
        # Interruption can occur after an effect/claim. No success or retry hint.
        reason = "host_completion_ambiguous"
    except Exception:
        reason = "host_operation_failed"
    print(_canonical({"schema_version": 1, "status": "denied", "reason": reason}))
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
