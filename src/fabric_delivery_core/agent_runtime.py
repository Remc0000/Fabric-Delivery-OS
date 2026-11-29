"""Trusted-host, one-attempt model execution; not an approval or hosting service."""

from __future__ import annotations

from dataclasses import asdict, dataclass, fields
import io
import json
import logging
import multiprocessing
import os
from pathlib import Path
import re
import sys
import threading
import time
from uuid import UUID

from .authorization import ExecutionManifest, _canonical, _text, sha256_digest
from .dispatch import DispatchClaim, DispatchProfile


_ENDPOINT = re.compile(
    r"https://[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.openai\.azure\.com\Z"
)
_REASONS = frozenset({
    "runtime_replay", "runtime_storage_failed", "runtime_binding_changed",
    "runtime_effect_not_permitted", "runtime_expired", "runtime_input_too_large",
    "runtime_bounds_mismatch", "runtime_cancelled", "runtime_timed_out",
    "runtime_termination_unconfirmed", "runtime_launch_failed",
    "runtime_provider_failed", "runtime_response_invalid", "runtime_usage_unknown",
    "runtime_token_bound_exceeded", "runtime_output_too_large",
    "runtime_identity_failed", "runtime_identity_mismatch",
    "runtime_sdk_unavailable", "runtime_sdk_version_mismatch",
})


class RuntimeDenied(Exception):
    """Closed failure reason; provider exceptions and private values are not output."""

    def __init__(self, reason: str) -> None:
        if reason not in _REASONS:
            raise ValueError("unsupported runtime reason")
        self.reason = reason
        super().__init__(reason)


def _uuid(value: object, name: str) -> None:
    if not isinstance(value, str):
        raise ValueError(f"{name} must be a canonical UUID")
    try:
        identifier = UUID(value)
    except ValueError:
        raise ValueError(f"{name} must be a canonical UUID") from None
    if str(identifier) != value or identifier.int == 0:
        raise ValueError(f"{name} must be a canonical nonzero UUID")


@dataclass(frozen=True)
class AgentRuntimeConfig:
    """Private reviewed model/identity configuration, never caller-selected tools."""

    endpoint: str
    deployment: str
    api_version: str
    tenant_id: str
    managed_identity_client_id: str
    managed_identity_object_id: str
    instructions: str
    max_input_bytes: int
    max_output_tokens: int
    max_output_bytes: int
    schema_version: int = 1

    def __post_init__(self) -> None:
        if type(self.schema_version) is not int or self.schema_version != 1:
            raise ValueError("unsupported runtime configuration version")
        if not isinstance(self.endpoint, str) or not _ENDPOINT.fullmatch(self.endpoint):
            raise ValueError("runtime requires a canonical public-cloud Azure OpenAI origin")
        if not isinstance(self.deployment, str) or not re.fullmatch(
            r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}", self.deployment
        ):
            raise ValueError("invalid model deployment")
        if not isinstance(self.api_version, str) or not re.fullmatch(
            r"20[0-9]{2}-[0-9]{2}-[0-9]{2}(?:-preview)?", self.api_version
        ):
            raise ValueError("an explicit model API version is required")
        for name in (
            "tenant_id", "managed_identity_client_id", "managed_identity_object_id",
        ):
            _uuid(getattr(self, name), name)
        _text(self.instructions, "instructions")
        for name, maximum in (
            ("max_input_bytes", 1_048_576), ("max_output_tokens", 16_384),
            ("max_output_bytes", 1_048_576),
        ):
            value = getattr(self, name)
            if type(value) is not int or not 1 <= value <= maximum:
                raise ValueError(f"invalid {name}")
        try:
            instructions_size = len(self.instructions.encode("utf-8"))
        except UnicodeError:
            raise ValueError("instructions must be valid UTF-8") from None
        if instructions_size >= self.max_input_bytes:
            raise ValueError("instructions exhaust the input byte bound")

    def to_json(self) -> str:
        return _canonical(asdict(self))

    @classmethod
    def from_json(cls, value: str) -> AgentRuntimeConfig:
        def unique(pairs: list[tuple[str, object]]) -> dict[str, object]:
            result: dict[str, object] = {}
            for key, item in pairs:
                if key in result:
                    raise ValueError("duplicate runtime configuration key")
                result[key] = item
            return result

        data = json.loads(value, object_pairs_hook=unique)
        if not isinstance(data, dict) or set(data) != {f.name for f in fields(cls)}:
            raise ValueError("runtime configuration keys must match version 1")
        return cls(**data)


def runtime_worker_digest(config: AgentRuntimeConfig) -> str:
    """Bind the private configuration and actual reviewed harness/adapter bytes."""
    directory = Path(__file__).parent
    try:
        sources = [
            sha256_digest((directory / name).read_bytes())
            for name in ("agent_runtime.py", "foundry_adapter.py")
        ]
    except OSError:
        raise RuntimeDenied("runtime_storage_failed") from None
    return sha256_digest(_canonical({
        "schema_version": 1, "configuration": config.to_json(), "sources": sources,
    }).encode("utf-8"))


def _write_new(path: Path, data: dict[str, object]) -> None:
    try:
        descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except FileExistsError:
        raise RuntimeDenied("runtime_replay") from None
    except OSError:
        raise RuntimeDenied("runtime_storage_failed") from None
    try:
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(_canonical(data).encode("utf-8"))
            stream.flush()
            os.fsync(stream.fileno())
    except OSError:
        raise RuntimeDenied("runtime_storage_failed") from None


def _foundry_child(config: AgentRuntimeConfig, prompt: str, payload_path: Path) -> None:
    # A child is a deadline boundary, not a sandbox for generated code.
    sys.stdout = io.StringIO()
    sys.stderr = io.StringIO()
    logging.disable(logging.CRITICAL)
    os.environ["OTEL_SDK_DISABLED"] = "true"
    os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
    import asyncio
    from .foundry_adapter import invoke_foundry

    try:
        packet = asyncio.run(invoke_foundry(config, prompt))
    except RuntimeDenied as exc:
        packet = {"reason": exc.reason}
    _write_new(payload_path, packet)


def _stop(process: multiprocessing.process.BaseProcess) -> None:
    if process.is_alive():
        process.terminate()
        process.join(1)
    if process.is_alive():
        process.kill()
        process.join(1)
    if process.is_alive():
        raise RuntimeDenied("runtime_termination_unconfirmed")


def _supervise(
    config: AgentRuntimeConfig, prompt: str, payload_path: Path,
    deadline: int, max_runtime_seconds: int, cancellation: threading.Event | None,
) -> None:
    started_wall = time.time()
    expires = time.monotonic() + min(max_runtime_seconds, deadline - started_wall)
    if cancellation is not None and cancellation.is_set():
        raise RuntimeDenied("runtime_cancelled")
    process = multiprocessing.get_context("spawn").Process(
        target=_foundry_child, args=(config, prompt, payload_path), daemon=True,
    )
    try:
        try:
            process.start()
        except (OSError, RuntimeError):
            raise RuntimeDenied("runtime_launch_failed") from None
        while process.is_alive():
            if cancellation is not None and cancellation.is_set():
                raise RuntimeDenied("runtime_cancelled")
            if (
                time.monotonic() >= expires or time.time() >= deadline
                or time.time() < started_wall
            ):
                raise RuntimeDenied("runtime_timed_out")
            process.join(min(0.05, max(0, expires - time.monotonic())))
        if cancellation is not None and cancellation.is_set():
            raise RuntimeDenied("runtime_cancelled")
        if time.monotonic() >= expires or time.time() >= deadline:
            raise RuntimeDenied("runtime_timed_out")
        if process.exitcode != 0:
            raise RuntimeDenied("runtime_provider_failed")
    finally:
        if process.pid is not None:
            _stop(process)
            process.close()


@dataclass(frozen=True)
class AgentRuntimeResult:
    """Private successful response with complete provider-reported token usage."""

    text: str
    input_tokens: int
    output_tokens: int
    total_tokens: int
    result_digest: str


def _read_result(path: Path, config: AgentRuntimeConfig, profile: DispatchProfile) -> dict:
    try:
        with path.open("rb") as stream:
            raw = stream.read(config.max_output_bytes * 6 + 4097)
    except OSError:
        raise RuntimeDenied("runtime_provider_failed") from None
    if len(raw) > config.max_output_bytes * 6 + 4096:
        raise RuntimeDenied("runtime_output_too_large")
    def unique(pairs: list[tuple[str, object]]) -> dict[str, object]:
        value: dict[str, object] = {}
        for key, item in pairs:
            if key in value:
                raise ValueError("duplicate response key")
            value[key] = item
        return value

    def finite(value: str) -> None:
        raise ValueError("nonfinite response value")

    try:
        packet = json.loads(raw, object_pairs_hook=unique, parse_constant=finite)
    except (ValueError, UnicodeError):
        raise RuntimeDenied("runtime_response_invalid") from None
    if not isinstance(packet, dict):
        raise RuntimeDenied("runtime_response_invalid")
    if set(packet) == {"reason"}:
        reason = packet["reason"]
        if not isinstance(reason, str) or reason not in _REASONS:
            raise RuntimeDenied("runtime_response_invalid")
        raise RuntimeDenied(reason)
    if set(packet) != {"text", "input_tokens", "output_tokens", "total_tokens"}:
        raise RuntimeDenied("runtime_response_invalid")
    if not isinstance(packet["text"], str) or not packet["text"].strip():
        raise RuntimeDenied("runtime_response_invalid")
    try:
        output_size = len(packet["text"].encode("utf-8"))
    except UnicodeError:
        raise RuntimeDenied("runtime_response_invalid") from None
    if output_size > config.max_output_bytes:
        raise RuntimeDenied("runtime_output_too_large")
    for name in ("input_tokens", "output_tokens", "total_tokens"):
        if type(packet[name]) is not int or not 0 <= packet[name] <= 2**63 - 1:
            raise RuntimeDenied("runtime_usage_unknown")
    if packet["total_tokens"] != packet["input_tokens"] + packet["output_tokens"]:
        raise RuntimeDenied("runtime_usage_unknown")
    if packet["input_tokens"] == 0 or packet["output_tokens"] == 0:
        raise RuntimeDenied("runtime_usage_unknown")
    if (
        packet["total_tokens"] > profile.max_tokens
        or packet["output_tokens"] > config.max_output_tokens
    ):
        raise RuntimeDenied("runtime_token_bound_exceeded")
    return packet


def run_agent_once(
    manifest: ExecutionManifest, profile: DispatchProfile, claim: DispatchClaim,
    config: AgentRuntimeConfig, prompt: str, *, private_directory: str | Path,
    cancellation: threading.Event | None = None,
) -> AgentRuntimeResult:
    """Run one fixed model request from a trusted host; never create or settle grants.

    The host must authenticate the claim, inspect storage ACLs, enforce input
    policy and separately authorize live effects. These objects are not authority.
    """
    for name in ("request_id", "execution_id", "claim_id"):
        _uuid(getattr(claim, name), name)
    directory = Path(private_directory).resolve()
    if str(directory).startswith(("\\\\", "//")) or not directory.is_dir():
        raise RuntimeDenied("runtime_storage_failed")
    binding = {
        "schema_version": 1, "request_id": claim.request_id,
        "execution_id": claim.execution_id, "claim_id": claim.claim_id,
        "manifest_digest": claim.manifest_digest, "profile_digest": claim.profile_digest,
    }
    prefix = directory / f"runtime-{claim.execution_id}"
    _write_new(Path(f"{prefix}.intent.json"), binding)
    result_path = Path(f"{prefix}.result.json")
    try:
        try:
            prompt_bytes = prompt.encode("utf-8") if isinstance(prompt, str) else None
        except UnicodeError:
            raise RuntimeDenied("runtime_binding_changed") from None
        if (
            type(claim.deadline) is not int or not 0 <= claim.deadline <= 2**63 - 1
            or claim.request_id != manifest.request_id
            or claim.manifest_digest != manifest.digest
            or claim.profile_digest != profile.digest
            or manifest.execution_profile_digest != profile.digest
            or profile.worker_digest != runtime_worker_digest(config)
            or prompt_bytes is None
            or manifest.input_digest != sha256_digest(prompt_bytes)
        ):
            raise RuntimeDenied("runtime_binding_changed")
        if manifest.action != "analyze" or not {
            "model:invoke", "private:result",
        }.issubset(manifest.permitted_effects):
            raise RuntimeDenied("runtime_effect_not_permitted")
        if (
            profile.max_calls != 1 or config.max_output_tokens > profile.max_tokens
            or profile.max_runtime_seconds > 1800
        ):
            raise RuntimeDenied("runtime_bounds_mismatch")
        now = time.time()
        if not manifest.created_at <= now < min(manifest.expires_at, claim.deadline):
            raise RuntimeDenied("runtime_expired")
        if len((config.instructions + prompt).encode("utf-8")) > config.max_input_bytes:
            raise RuntimeDenied("runtime_input_too_large")
        payload_path = Path(f"{prefix}.payload.json")
        _supervise(
            config, prompt, payload_path, min(claim.deadline, manifest.expires_at),
            profile.max_runtime_seconds, cancellation,
        )
        packet = _read_result(payload_path, config, profile)
        if time.time() >= min(claim.deadline, manifest.expires_at):
            raise RuntimeDenied("runtime_timed_out")
    except RuntimeDenied as exc:
        _write_new(result_path, {**binding, "status": "failed", "reason": exc.reason})
        raise
    digest = sha256_digest(_canonical(packet).encode("utf-8"))
    _write_new(result_path, {**binding, "status": "completed", "result_digest": digest, **packet})
    return AgentRuntimeResult(
        packet["text"], packet["input_tokens"], packet["output_tokens"],
        packet["total_tokens"], digest,
    )
