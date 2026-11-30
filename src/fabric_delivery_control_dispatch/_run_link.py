"""Trusted-host, one-attempt control-workflow dispatch run link; never authority.

All APIs are privileged host-library calls, not agent tools. The host-supplied
transport authenticates itself; this module never receives credentials and
never treats caller values, JSON, booleans or responses as authenticated
admission, App/installation provenance, human approval or a grant.
"""

from __future__ import annotations

import base64
import binascii
from dataclasses import asdict, dataclass, field, fields
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import time
from typing import Callable, Protocol
from urllib.parse import quote
from uuid import UUID, uuid4

from fabric_delivery_core.approval_broker import ApprovalBrokerDenied, _local_path
from fabric_delivery_core.authorization import _canonical, sha256_digest


API_ORIGIN = "https://api.github.com"
HTML_ORIGIN = "https://github.com"
API_VERSION = "2026-03-10"
USER_AGENT = "fabric-delivery-control-dispatch"
ADMISSION_PROVENANCE = "caller_asserted_unauthenticated"
LIVE_INSTALLATION_AUTHENTICATION = "unknown"
BLOCKERS = (
    "admission_unauthenticated",
    "transport_authentication_unverified",
    "github_app_provenance_unverified",
    "live_installation_authentication_unknown",
    "native_approval_not_observed",
    "execution_authority_absent",
)
STATES = ("RUN_REGISTERED", "DENIED", "UNKNOWN")
_MAX_BODY = 1_048_576
_MAX_RECORD = 262_144
_CLOCK_SKEW = 5
_ACTIVE = frozenset({"requested", "queued", "pending", "waiting", "in_progress"})
_CONCLUSIONS = frozenset({
    "success", "failure", "cancelled", "skipped", "timed_out", "action_required",
    "neutral", "stale", "startup_failure",
})
_JSON_TYPES = frozenset({"application/json", "application/json; charset=utf-8"})
_FORBIDDEN_HEADERS = frozenset({"authorization", "cookie", "proxy-authorization"})
_REASONS = frozenset({
    "run_link_invalid_inputs", "run_link_attempt_burned", "run_link_storage_unavailable",
    "run_link_record_corrupt", "run_link_clock_unhealthy", "run_link_expired",
    "run_link_repository_mismatch", "run_link_workflow_mismatch",
    "run_link_workflow_content_mismatch", "run_link_ref_drift",
    "run_link_metadata_unavailable", "run_link_response_invalid",
    "run_link_dispatch_unknown", "run_link_legacy_no_content", "run_link_run_mismatch",
    "run_link_run_state_unsupported", "run_link_run_replayed", "run_link_incomplete",
    "run_link_not_registered", "run_link_contract_changed",
    "run_link_authority_unsupported",
})
_UNKNOWN_REASONS = frozenset({
    "run_link_dispatch_unknown", "run_link_legacy_no_content", "run_link_response_invalid",
})
_SLUG = re.compile(r"[A-Za-z0-9_.-]{1,100}\Z")
_SHA = re.compile(r"[0-9a-f]{40}\Z")
_DIGEST = re.compile(r"sha256:[0-9a-f]{64}\Z")
_WORKFLOW = re.compile(r"\.github/workflows/[A-Za-z0-9_.-]+\.ya?ml\Z")
_BRANCH = re.compile(r"refs/heads/[A-Za-z0-9._/-]+\Z")
_INPUT = re.compile(r"[A-Za-z_][A-Za-z0-9_-]{0,63}\Z")
_OPAQUE = re.compile(r"[A-Za-z0-9_-]{32}\Z")
_DATE = re.compile(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ\Z")


class RunLinkDenied(Exception):
    """Closed sanitized reason; never includes paths, bodies, tokens or provider text."""

    def __init__(self, reason: str) -> None:
        self.reason = reason if type(reason) is str and reason in _REASONS else "run_link_invalid_inputs"
        super().__init__(self.reason)


class RunLinkTransportError(Exception):
    """Declared transport failure; the effect of a POST that raised is unknown."""


def _positive(value: object, name: str) -> None:
    if type(value) is not int or not 1 <= value <= 2**63 - 1:
        raise ValueError(f"{name} must be a positive signed-64-bit integer")


def _time(value: object, name: str) -> None:
    if type(value) is not int or not 0 <= value <= 2**63 - 1:
        raise ValueError(f"{name} must be a nonnegative signed-64-bit Unix second")


def _digest(value: object, name: str) -> None:
    if type(value) is not str or _DIGEST.fullmatch(value) is None:
        raise ValueError(f"{name} must be a lowercase sha256 digest")


def _short(value: object, name: str) -> None:
    if (
        type(value) is not str or not 1 <= len(value) <= 256 or value != value.strip()
        or any(ord(char) < 32 or ord(char) == 127 for char in value)
    ):
        raise ValueError(f"{name} must be bounded trimmed text")


def _uuid4(value: object, name: str) -> None:
    if type(value) is not str:
        raise ValueError(f"{name} must be a canonical UUID4")
    try:
        parsed = UUID(value)
    except ValueError:
        raise ValueError(f"{name} must be a canonical UUID4") from None
    if parsed.version != 4 or str(parsed) != value:
        raise ValueError(f"{name} must be a canonical UUID4")


def _unique(pairs: list[tuple[str, object]]) -> dict:
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result


def _no_constant(_: str) -> None:
    raise ValueError("nonfinite JSON value")


def _no_float(_: str) -> None:
    raise ValueError("non-integer JSON number")


def _strict_json(raw: object, *, floats: bool, maximum: int = _MAX_BODY) -> object:
    if type(raw) is not bytes or len(raw) > maximum:
        raise ValueError("bounded JSON bytes required")
    text = raw.decode("utf-8")
    if text.startswith("\ufeff"):
        raise ValueError("byte-order mark refused")
    hooks = {"object_pairs_hook": _unique, "parse_constant": _no_constant}
    if not floats:
        hooks["parse_float"] = _no_float
    return json.loads(text, **hooks)


def _exact(value: object, cls: type) -> dict:
    names = {item.name for item in fields(cls)}
    if type(value) is not dict or set(value) != names:
        raise ValueError("record keys must match the exact schema")
    return value


@dataclass(frozen=True)
class DispatchContract:
    """Reviewed PRIVATE dispatch configuration; never accepted from callbacks or models."""

    repository_owner: str
    repository_name: str
    repository_id: int
    repository_owner_id: int
    workflow_id: int
    workflow_path: str
    workflow_commit: str
    workflow_digest: str
    trusted_ref: str
    gate_environment: str
    environment_id: int
    native_policy_digest: str
    oidc_policy_digest: str
    correlation_input: str
    max_run_age_seconds: int
    schema_version: int = 1

    def __post_init__(self) -> None:
        if type(self.schema_version) is not int or self.schema_version != 1:
            raise ValueError("unsupported dispatch contract version")
        for name in ("repository_owner", "repository_name"):
            value = getattr(self, name)
            if type(value) is not str or _SLUG.fullmatch(value) is None or value in (".", ".."):
                raise ValueError(f"{name} must be a repository routing segment")
        for name in ("repository_id", "repository_owner_id", "workflow_id", "environment_id"):
            _positive(getattr(self, name), name)
        if type(self.workflow_path) is not str or _WORKFLOW.fullmatch(self.workflow_path) is None:
            raise ValueError("an exact workflow YAML path is required")
        if type(self.workflow_commit) is not str or _SHA.fullmatch(self.workflow_commit) is None:
            raise ValueError("workflow_commit must be a full lowercase Git SHA")
        for name in ("workflow_digest", "native_policy_digest", "oidc_policy_digest"):
            _digest(getattr(self, name), name)
        if type(self.trusted_ref) is str and self.trusted_ref.startswith("refs/tags/"):
            raise ValueError("tag refs are unsupported; use an exact branch ref")
        name = self.trusted_ref.removeprefix("refs/heads/") if type(self.trusted_ref) is str else ""
        if (
            type(self.trusted_ref) is not str or len(self.trusted_ref) > 256
            or _BRANCH.fullmatch(self.trusted_ref) is None
            or not name or name.startswith(("/", "-", ".")) or name.endswith(("/", ".", ".lock"))
            or ".." in name or "//" in name or "/." in name
        ):
            raise ValueError("an exact branch ref is required; patterns are unsupported")
        _short(self.gate_environment, "gate_environment")
        if type(self.correlation_input) is not str or _INPUT.fullmatch(self.correlation_input) is None:
            raise ValueError("correlation_input must be one workflow input name")
        if type(self.max_run_age_seconds) is not int or not 1 <= self.max_run_age_seconds <= 86400:
            raise ValueError("max_run_age_seconds must be within one day")

    @property
    def branch(self) -> str:
        return self.trusted_ref.removeprefix("refs/heads/")

    @property
    def digest(self) -> str:
        return sha256_digest(_canonical(asdict(self)).encode("utf-8"))


@dataclass(frozen=True)
class DispatchRequest:
    """Caller-asserted private request binding; NOT authenticated admission."""

    request_id: str
    manifest_digest: str
    registry_digest: str
    scope_evidence_digest: str
    stage: str
    not_after: int
    schema_version: int = 1

    def __post_init__(self) -> None:
        if type(self.schema_version) is not int or self.schema_version != 1:
            raise ValueError("unsupported dispatch request version")
        _uuid4(self.request_id, "request_id")
        for name in ("manifest_digest", "registry_digest", "scope_evidence_digest"):
            _digest(getattr(self, name), name)
        _short(self.stage, "stage")
        _time(self.not_after, "not_after")

    @property
    def admission_provenance(self) -> str:
        return ADMISSION_PROVENANCE


@dataclass(frozen=True)
class FixedRequest:
    """One fixed-origin request built by this module; it never carries credentials."""

    method: str
    url: str
    headers: tuple[tuple[str, str], ...]
    body: bytes | None = field(default=None, repr=False)

    def __post_init__(self) -> None:
        if self.method not in ("GET", "POST") or (self.method == "POST") != (self.body is not None):
            raise ValueError("unsupported fixed request")
        if type(self.url) is not str or not self.url.startswith(API_ORIGIN + "/repos/"):
            raise ValueError("only fixed-origin repository paths are supported")
        if any(name.lower() in _FORBIDDEN_HEADERS for name, _ in self.headers):
            raise ValueError("credential headers are never built here")


@dataclass(frozen=True)
class FixedResponse:
    """Transport result: status, FINAL URL (no redirects followed), headers, bounded bytes."""

    status: int
    url: str
    headers: tuple[tuple[str, str], ...]
    body: bytes = field(repr=False)


class TrustedRunLinkTransport(Protocol):
    """Privileged host dependency that authenticates itself to the fixed origin only.

    It must use TLS, follow no redirects, bound time/size, never log bodies and
    raise ``RunLinkTransportError``/``TimeoutError``/``OSError`` on failure.
    """

    def send(self, request: FixedRequest) -> FixedResponse: ...


@dataclass(frozen=True)
class RunLink:
    """Private known-run association (contract unit 3 schema); not authority."""

    schema_version: int
    dispatch_id: str
    request_id: str
    manifest_digest: str
    registry_digest: str
    scope_evidence_digest: str
    repository_id: int
    repository_owner_id: str
    workflow_id: int
    workflow_path: str
    workflow_commit: str
    workflow_digest: str
    trusted_ref: str
    run_id: int
    run_attempt: int
    gate_environment: str
    environment_id: int
    native_policy_digest: str
    oidc_policy_digest: str
    dispatch_api_version: str
    dispatch_body_digest: str
    dispatch_response_digest: str
    dispatched_at: int
    registered_at: int
    expires_at: int

    def __post_init__(self) -> None:
        if type(self.schema_version) is not int or self.schema_version != 1:
            raise ValueError("unsupported run link version")
        _uuid4(self.dispatch_id, "dispatch_id")
        _uuid4(self.request_id, "request_id")
        for item in fields(self):
            if item.name.endswith("_digest"):
                _digest(getattr(self, item.name), item.name)
        for name in ("repository_id", "workflow_id", "run_id", "environment_id"):
            _positive(getattr(self, name), name)
        if (
            type(self.repository_owner_id) is not str
            or re.fullmatch(r"[1-9][0-9]{0,18}", self.repository_owner_id) is None
            or int(self.repository_owner_id) > 2**63 - 1
        ):
            raise ValueError("repository_owner_id must be a decimal identifier")
        if type(self.run_attempt) is not int or self.run_attempt != 1:
            raise ValueError("only run attempt 1 is supported")
        if self.dispatch_api_version != API_VERSION:
            raise ValueError("unsupported dispatch API version")
        if type(self.workflow_path) is not str or _WORKFLOW.fullmatch(self.workflow_path) is None:
            raise ValueError("invalid workflow path")
        if type(self.workflow_commit) is not str or _SHA.fullmatch(self.workflow_commit) is None:
            raise ValueError("invalid workflow commit")
        if type(self.trusted_ref) is not str or _BRANCH.fullmatch(self.trusted_ref) is None or len(self.trusted_ref) > 256:
            raise ValueError("invalid trusted ref")
        _short(self.gate_environment, "gate_environment")
        for name in ("dispatched_at", "registered_at", "expires_at"):
            _time(getattr(self, name), name)
        if not self.dispatched_at <= self.registered_at < self.expires_at:
            raise ValueError("run link time bounds invalid")

    @property
    def execution_enabled(self) -> bool:
        return False

    def to_approval_binding(self) -> object:
        raise RunLinkDenied("run_link_authority_unsupported")

    def to_json(self) -> str:
        return _canonical(asdict(self))

    @classmethod
    def from_json(cls, value: str) -> RunLink:
        if type(value) is not str:
            raise ValueError("run link JSON text required")
        return cls(**_exact(_strict_json(value.encode("utf-8"), floats=False, maximum=_MAX_RECORD), cls))

    @property
    def digest(self) -> str:
        return sha256_digest(self.to_json().encode("utf-8"))

    def to_registered_control_run(self) -> object:
        """Project to the existing core record; requires the core ``github`` extra."""
        from fabric_delivery_core.github_approval import RegisteredControlRun

        return RegisteredControlRun(
            self.request_id, self.manifest_digest, self.native_policy_digest,
            self.repository_id, self.run_id, 1, self.dispatched_at,
        )


@dataclass(frozen=True)
class RunLinkReceipt:
    """Terminal private, nonsecret receipt. ``execution_enabled`` is always false."""

    request_id: str
    dispatch_id: str
    intent_digest: str
    contract_digest: str
    state: str
    reason: str | None
    observed_run_id: int | None
    run_link: RunLink | None
    metadata_digest: str | None
    recorded_at: int
    schema_version: int = 1

    def __post_init__(self) -> None:
        if type(self.schema_version) is not int or self.schema_version != 1:
            raise ValueError("unsupported receipt version")
        _uuid4(self.request_id, "request_id")
        _uuid4(self.dispatch_id, "dispatch_id")
        _digest(self.intent_digest, "intent_digest")
        _digest(self.contract_digest, "contract_digest")
        _time(self.recorded_at, "recorded_at")
        if self.observed_run_id is not None:
            _positive(self.observed_run_id, "observed_run_id")
        if self.metadata_digest is not None:
            _digest(self.metadata_digest, "metadata_digest")
        if self.state == "RUN_REGISTERED":
            if (
                self.reason is not None or type(self.run_link) is not RunLink
                or self.metadata_digest is None
                or self.observed_run_id != self.run_link.run_id
                or (self.run_link.request_id, self.run_link.dispatch_id)
                != (self.request_id, self.dispatch_id)
            ):
                raise ValueError("inconsistent registered receipt")
        elif self.state in ("DENIED", "UNKNOWN"):
            if self.reason not in _REASONS or self.run_link is not None:
                raise ValueError("inconsistent terminal receipt")
            if self.state == "UNKNOWN" and (
                self.observed_run_id is not None or self.reason not in _UNKNOWN_REASONS
            ):
                raise ValueError("unknown outcomes carry no run")
        else:
            raise ValueError("unsupported receipt state")

    @property
    def execution_enabled(self) -> bool:
        return False

    @property
    def blockers(self) -> tuple[str, ...]:
        return BLOCKERS

    def to_approval_binding(self) -> object:
        raise RunLinkDenied("run_link_authority_unsupported")

    def to_json(self) -> str:
        data = asdict(self)
        data.update(
            execution_enabled=False, blockers=list(BLOCKERS),
            admission_provenance=ADMISSION_PROVENANCE,
            live_installation_authentication=LIVE_INSTALLATION_AUTHENTICATION,
        )
        return _canonical(data)

    @classmethod
    def from_json(cls, value: str) -> RunLinkReceipt:
        if type(value) is not str:
            raise ValueError("receipt JSON text required")
        data = _strict_json(value.encode("utf-8"), floats=False, maximum=_MAX_RECORD)
        constants = {
            "execution_enabled": False, "blockers": list(BLOCKERS),
            "admission_provenance": ADMISSION_PROVENANCE,
            "live_installation_authentication": LIVE_INSTALLATION_AUTHENTICATION,
        }
        if type(data) is not dict:
            raise ValueError("receipt object required")
        for key, expected in constants.items():
            if key not in data:
                raise ValueError("execution remains disabled and unauthenticated")
            value = data.pop(key)
            if type(value) is not type(expected) or value != expected:
                raise ValueError("execution remains disabled and unauthenticated")
        data = _exact(data, cls)
        if data["run_link"] is not None:
            data["run_link"] = RunLink(**_exact(data["run_link"], RunLink))
        return cls(**data)

    @property
    def digest(self) -> str:
        return sha256_digest(self.to_json().encode("utf-8"))


@dataclass(frozen=True)
class RunLinkSnapshot:
    """Read-only state. An intent without terminal receipt is UNKNOWN, never pending success."""

    request_id: str
    dispatch_id: str
    intent_digest: str
    state: str
    reason: str | None
    receipt: RunLinkReceipt | None


@dataclass(frozen=True)
class KnownRunObservation:
    """Read-only re-verification of a registered link; not approval or authority."""

    run_link_digest: str
    run_id: int
    status: str
    conclusion: str | None
    metadata_digest: str
    observed_at: int

    @property
    def execution_enabled(self) -> bool:
        return False

    def to_approval_binding(self) -> object:
        raise RunLinkDenied("run_link_authority_unsupported")


def _headers(post: bool) -> tuple[tuple[str, str], ...]:
    headers = [
        ("Accept", "application/vnd.github+json"),
        ("User-Agent", USER_AGENT),
        ("X-GitHub-Api-Version", API_VERSION),
    ]
    if post:
        headers.append(("Content-Type", "application/json"))
    return tuple(headers)


def _route(contract: DispatchContract) -> str:
    return f"{API_ORIGIN}/repos/{quote(contract.repository_owner, safe='')}/{quote(contract.repository_name, safe='')}"


def _get(url: str) -> FixedRequest:
    return FixedRequest("GET", url, _headers(False))


def dispatch_body(contract: DispatchContract, correlation: str) -> bytes:
    """Exact public body: branch name plus ONE opaque random correlation input."""
    if type(correlation) is not str or _OPAQUE.fullmatch(correlation) is None:
        raise ValueError("correlation must be a generated opaque value")
    return _canonical({
        "inputs": {contract.correlation_input: correlation}, "ref": contract.branch,
    }).encode("utf-8")


def _response(response: object, request: FixedRequest) -> FixedResponse:
    if (
        type(response) is not FixedResponse
        or type(response.status) is not int or not 100 <= response.status <= 599
        or type(response.url) is not str or response.url != request.url
        or type(response.headers) is not tuple or len(response.headers) > 256
        or type(response.body) is not bytes or len(response.body) > _MAX_BODY
    ):
        raise RunLinkDenied("run_link_response_invalid")
    names: dict[str, str] = {}
    for pair in response.headers:
        if (
            type(pair) is not tuple or len(pair) != 2
            or type(pair[0]) is not str or type(pair[1]) is not str
            or len(pair[0]) > 256 or len(pair[1]) > 8192
            or pair[0].lower() in names
        ):
            raise RunLinkDenied("run_link_response_invalid")
        names[pair[0].lower()] = pair[1]
    selected = names.get("x-github-api-version-selected")
    if selected is not None and selected != API_VERSION:
        raise RunLinkDenied("run_link_response_invalid")
    if response.status == 200 and names.get("content-type", "").lower() not in _JSON_TYPES:
        raise RunLinkDenied("run_link_response_invalid")
    return response


def _read(transport: TrustedRunLinkTransport, url: str) -> dict:
    request = _get(url)
    try:
        response = transport.send(request)
    except (RunLinkTransportError, TimeoutError, OSError):
        raise RunLinkDenied("run_link_metadata_unavailable") from None
    response = _response(response, request)
    if response.status != 200:
        raise RunLinkDenied("run_link_metadata_unavailable")
    try:
        data = _strict_json(response.body, floats=True)
    except (ValueError, UnicodeError, RecursionError):
        raise RunLinkDenied("run_link_response_invalid") from None
    if type(data) is not dict:
        raise RunLinkDenied("run_link_response_invalid")
    return data


def _id(value: object) -> int:
    if type(value) is not int or not 1 <= value <= 2**63 - 1:
        raise RunLinkDenied("run_link_response_invalid")
    return value


def _child(data: dict, name: str) -> dict:
    value = data.get(name)
    if type(value) is not dict:
        raise RunLinkDenied("run_link_response_invalid")
    return value


def _check_repository(data: dict, contract: DispatchContract) -> dict:
    checked = {
        "id": _id(data.get("id")),
        "owner_id": _id(_child(data, "owner").get("id")),
        "full_name": data.get("full_name"),
        "archived": data.get("archived"),
        "disabled": data.get("disabled"),
    }
    if checked != {
        "id": contract.repository_id, "owner_id": contract.repository_owner_id,
        "full_name": f"{contract.repository_owner}/{contract.repository_name}",
        "archived": False, "disabled": False,
    }:
        raise RunLinkDenied("run_link_repository_mismatch")
    return checked


def _check_workflow(data: dict, contract: DispatchContract) -> dict:
    checked = {"id": _id(data.get("id")), "path": data.get("path"), "state": data.get("state")}
    if checked != {"id": contract.workflow_id, "path": contract.workflow_path, "state": "active"}:
        raise RunLinkDenied("run_link_workflow_mismatch")
    return checked


def _check_contents(data: dict, contract: DispatchContract) -> dict:
    content = data.get("content")
    if (
        data.get("type") != "file" or data.get("path") != contract.workflow_path
        or data.get("encoding") != "base64" or type(content) is not str
    ):
        raise RunLinkDenied("run_link_workflow_content_mismatch")
    try:
        raw = base64.b64decode("".join(content.splitlines()), validate=True)
    except (ValueError, binascii.Error):
        raise RunLinkDenied("run_link_workflow_content_mismatch") from None
    digest = sha256_digest(raw)
    if digest != contract.workflow_digest:
        raise RunLinkDenied("run_link_workflow_content_mismatch")
    return {"path": contract.workflow_path, "digest": digest}


def _check_ref(data: dict, contract: DispatchContract) -> dict:
    target = _child(data, "object")
    checked = {"ref": data.get("ref"), "type": target.get("type"), "sha": target.get("sha")}
    if checked != {"ref": contract.trusted_ref, "type": "commit", "sha": contract.workflow_commit}:
        raise RunLinkDenied("run_link_ref_drift")
    return checked


def _created(value: object) -> int:
    if type(value) is not str or _DATE.fullmatch(value) is None:
        raise RunLinkDenied("run_link_response_invalid")
    try:
        return int(datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp())
    except (ValueError, OverflowError):
        raise RunLinkDenied("run_link_response_invalid") from None


def _check_run(
    data: dict, contract: DispatchContract, run_id: int, dispatched_at: int, now: int,
    *, registration: bool,
) -> dict:
    checked = {
        "id": _id(data.get("id")),
        "repository_id": _id(_child(data, "repository").get("id")),
        "head_repository_id": _id(_child(data, "head_repository").get("id")),
        "workflow_id": _id(data.get("workflow_id")),
        "path": data.get("path"),
        "event": data.get("event"),
        "head_branch": data.get("head_branch"),
        "head_sha": data.get("head_sha"),
        "run_attempt": data.get("run_attempt"),
        "referenced_workflows": data.get("referenced_workflows") or [],
    }
    if type(checked["run_attempt"]) is not int or checked != {
        "id": run_id, "repository_id": contract.repository_id,
        "head_repository_id": contract.repository_id, "workflow_id": contract.workflow_id,
        "path": contract.workflow_path, "event": "workflow_dispatch",
        "head_branch": contract.branch, "head_sha": contract.workflow_commit,
        "run_attempt": 1, "referenced_workflows": [],
    }:
        raise RunLinkDenied("run_link_run_mismatch")
    status, conclusion = data.get("status"), data.get("conclusion")
    if not (
        (status in _ACTIVE and conclusion is None)
        or (not registration and status == "completed" and conclusion in _CONCLUSIONS)
    ):
        raise RunLinkDenied("run_link_run_state_unsupported")
    created = _created(data.get("created_at"))
    if not dispatched_at - _CLOCK_SKEW <= created <= now + _CLOCK_SKEW:
        raise RunLinkDenied("run_link_run_mismatch")
    return dict(checked, status=status, conclusion=conclusion, created_at=created)


def _clock(clock: Callable[[], int] | None) -> int:
    value = clock() if clock is not None else time.time_ns() // 1_000_000_000
    if type(value) is not int or not 0 <= value <= 2**63 - 1:
        raise RunLinkDenied("run_link_clock_unhealthy")
    return value


def _validate(contract: object, request: object | None = None) -> None:
    try:
        if type(contract) is not DispatchContract or DispatchContract(**asdict(contract)) != contract:
            raise ValueError()
        if request is not None and (
            type(request) is not DispatchRequest or DispatchRequest(**asdict(request)) != request
        ):
            raise ValueError()
    except (ValueError, TypeError):
        raise RunLinkDenied("run_link_invalid_inputs") from None


def _key(request_id: str) -> str:
    return hashlib.sha256(request_id.encode("ascii")).hexdigest()


class RunLinkStore:
    """Private local directory of exclusive write-once files; not a ledger or registry."""

    def __init__(self, directory: str | Path) -> None:
        if not isinstance(directory, (str, Path)) or not str(directory):
            raise RunLinkDenied("run_link_storage_unavailable")
        self._directory = Path(directory)
        self._path("probe", existing=False)

    def __repr__(self) -> str:
        return "RunLinkStore(<private>)"

    def _path(self, name: str, *, existing: bool) -> Path:
        try:
            return _local_path(self._directory / name, existing=existing)
        except ApprovalBrokerDenied:
            raise RunLinkDenied("run_link_storage_unavailable") from None

    def _write_new(self, name: str, data: dict, exists_reason: str) -> None:
        path = self._path(name, existing=False)
        flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOINHERIT", 0)
        try:
            descriptor = os.open(path, flags, 0o600)
        except FileExistsError:
            raise RunLinkDenied(exists_reason) from None
        except OSError:
            raise RunLinkDenied("run_link_storage_unavailable") from None
        try:
            with os.fdopen(descriptor, "wb") as stream:
                stream.write(_canonical(data).encode("utf-8"))
                stream.flush()
                os.fsync(stream.fileno())
            if os.name == "posix":
                directory = os.open(self._directory, os.O_RDONLY)
                try:
                    os.fsync(directory)
                finally:
                    os.close(directory)
        except OSError:
            raise RunLinkDenied("run_link_storage_unavailable") from None

    def _load(self, name: str) -> dict | None:
        candidate = self._directory / name
        try:
            if not candidate.exists():
                return None
        except OSError:
            raise RunLinkDenied("run_link_storage_unavailable") from None
        path = self._path(name, existing=True)
        try:
            with path.open("rb") as stream:
                raw = stream.read(_MAX_RECORD + 1)
        except OSError:
            raise RunLinkDenied("run_link_storage_unavailable") from None
        try:
            data = _strict_json(raw, floats=False, maximum=_MAX_RECORD)
        except (ValueError, UnicodeError, RecursionError):
            raise RunLinkDenied("run_link_record_corrupt") from None
        if type(data) is not dict:
            raise RunLinkDenied("run_link_record_corrupt")
        return data

    def _terminal(
        self, intent: dict, state: str, reason: str | None, now: int, *,
        run_id: int | None = None, link: RunLink | None = None, metadata: str | None = None,
    ) -> RunLinkReceipt:
        receipt = RunLinkReceipt(
            intent["request"]["request_id"], intent["dispatch_id"],
            sha256_digest(_canonical(intent).encode("utf-8")), intent["contract_digest"],
            state, reason, run_id, link, metadata, now,
        )
        self._write_new(
            _key(receipt.request_id) + ".terminal.json",
            json.loads(receipt.to_json()), "run_link_record_corrupt",
        )
        return receipt

    def dispatch_once(
        self,
        contract: DispatchContract,
        request: DispatchRequest,
        transport: TrustedRunLinkTransport,
        *,
        clock: Callable[[], int] | None = None,
    ) -> RunLinkReceipt:
        """Make at most one dispatch POST for this request, ever; never retry or adopt."""
        _validate(contract, request)
        if not callable(getattr(transport, "send", None)):
            raise RunLinkDenied("run_link_invalid_inputs")
        dispatched_at = _clock(clock)
        if dispatched_at >= request.not_after:
            raise RunLinkDenied("run_link_expired")
        dispatch_id = str(uuid4())
        correlation = secrets.token_urlsafe(24)
        body = dispatch_body(contract, correlation)
        route = _route(contract)
        post = FixedRequest(
            "POST", f"{route}/actions/workflows/{contract.workflow_id}/dispatches",
            _headers(True), body,
        )
        intent = {
            "schema_version": 1, "kind": "run_link_intent", "dispatch_id": dispatch_id,
            "request": asdict(request), "contract": asdict(contract),
            "contract_digest": contract.digest, "admission_provenance": ADMISSION_PROVENANCE,
            "dispatch_api_version": API_VERSION, "dispatch_url": post.url,
            "dispatch_body_digest": sha256_digest(body), "correlation": correlation,
            "dispatched_at": dispatched_at,
        }
        key = _key(request.request_id)
        # The exclusive intent burns this request before any read or POST.
        self._write_new(key + ".intent.json", intent, "run_link_attempt_burned")

        try:
            pre = {
                "repository": _check_repository(_read(transport, route), contract),
                "workflow": _check_workflow(
                    _read(transport, f"{route}/actions/workflows/{contract.workflow_id}"), contract,
                ),
                "contents": _check_contents(_read(
                    transport,
                    f"{route}/contents/{quote(contract.workflow_path, safe='/')}?ref={contract.workflow_commit}",
                ), contract),
                "ref": _check_ref(_read(
                    transport, f"{route}/git/ref/heads/{quote(contract.branch, safe='/')}",
                ), contract),
            }
        except RunLinkDenied as denied:
            self._terminal(intent, "DENIED", denied.reason, _clock(clock))
            raise

        try:
            raw = transport.send(post)
        except (RunLinkTransportError, TimeoutError, OSError):
            self._terminal(intent, "UNKNOWN", "run_link_dispatch_unknown", dispatched_at)
            raise RunLinkDenied("run_link_dispatch_unknown") from None
        try:
            response = _response(raw, post)
            if response.status == 204:
                raise RunLinkDenied("run_link_legacy_no_content")
            if response.status != 200:
                raise RunLinkDenied("run_link_dispatch_unknown")
            run_id = self._run_id(response.body, contract)
        except RunLinkDenied as denied:
            reason = denied.reason if denied.reason in _UNKNOWN_REASONS else "run_link_response_invalid"
            self._terminal(intent, "UNKNOWN", reason, dispatched_at)
            raise RunLinkDenied(reason) from None

        try:
            now = _clock(clock)
            if now < dispatched_at:
                raise RunLinkDenied("run_link_clock_unhealthy")
            run = _check_run(
                _read(transport, f"{route}/actions/runs/{run_id}"), contract, run_id,
                dispatched_at, now, registration=True,
            )
            post_checks = {
                "workflow": _check_workflow(
                    _read(transport, f"{route}/actions/workflows/{contract.workflow_id}"), contract,
                ),
                "ref": _check_ref(_read(
                    transport, f"{route}/git/ref/heads/{quote(contract.branch, safe='/')}",
                ), contract),
            }
            registered_at = _clock(clock)
            expires_at = min(request.not_after, dispatched_at + contract.max_run_age_seconds)
            if registered_at < now:
                raise RunLinkDenied("run_link_clock_unhealthy")
            if registered_at >= expires_at:
                raise RunLinkDenied("run_link_expired")
            link = RunLink(
                1, dispatch_id, request.request_id, request.manifest_digest,
                request.registry_digest, request.scope_evidence_digest,
                contract.repository_id, str(contract.repository_owner_id), contract.workflow_id,
                contract.workflow_path, contract.workflow_commit, contract.workflow_digest,
                contract.trusted_ref, run_id, 1, contract.gate_environment,
                contract.environment_id, contract.native_policy_digest,
                contract.oidc_policy_digest, API_VERSION, sha256_digest(body),
                sha256_digest(response.body), dispatched_at, registered_at, expires_at,
            )
            metadata = sha256_digest(_canonical(
                {"pre": pre, "run": run, "post": post_checks},
            ).encode("utf-8"))
            self._write_new(
                f"run-{contract.repository_id}-{run_id}.claim",
                {"request_id": request.request_id, "dispatch_id": dispatch_id},
                "run_link_run_replayed",
            )
        except RunLinkDenied as denied:
            if denied.reason == "run_link_storage_unavailable":
                raise
            self._terminal(intent, "DENIED", denied.reason, _clock(clock), run_id=run_id)
            raise
        return self._terminal(
            intent, "RUN_REGISTERED", None, registered_at,
            run_id=run_id, link=link, metadata=metadata,
        )

    @staticmethod
    def _run_id(body: bytes, contract: DispatchContract) -> int:
        try:
            data = _strict_json(body, floats=False)
        except (ValueError, UnicodeError, RecursionError):
            raise RunLinkDenied("run_link_response_invalid") from None
        if type(data) is not dict or set(data) != {"workflow_run_id", "run_url", "html_url"}:
            raise RunLinkDenied("run_link_response_invalid")
        run_id = _id(data["workflow_run_id"])
        repository = f"{contract.repository_owner}/{contract.repository_name}"
        if (
            data["run_url"] != f"{API_ORIGIN}/repos/{repository}/actions/runs/{run_id}"
            or data["html_url"] != f"{HTML_ORIGIN}/{repository}/actions/runs/{run_id}"
        ):
            raise RunLinkDenied("run_link_response_invalid")
        return run_id

    def inspect(self, request_id: str) -> RunLinkSnapshot | None:
        """Read stored state without network; intent without terminal is UNKNOWN."""
        try:
            _uuid4(request_id, "request_id")
        except ValueError:
            raise RunLinkDenied("run_link_invalid_inputs") from None
        key = _key(request_id)
        intent = self._load(key + ".intent.json")
        if intent is None:
            return None
        try:
            if (
                set(intent) != {
                    "schema_version", "kind", "dispatch_id", "request", "contract",
                    "contract_digest", "admission_provenance", "dispatch_api_version",
                    "dispatch_url", "dispatch_body_digest", "correlation", "dispatched_at",
                }
                or intent["schema_version"] != 1 or intent["kind"] != "run_link_intent"
                or intent["admission_provenance"] != ADMISSION_PROVENANCE
                or intent["dispatch_api_version"] != API_VERSION
            ):
                raise ValueError()
            request = DispatchRequest(**_exact(intent["request"], DispatchRequest))
            contract = DispatchContract(**_exact(intent["contract"], DispatchContract))
            _uuid4(intent["dispatch_id"], "dispatch_id")
            if (
                request.request_id != request_id or contract.digest != intent["contract_digest"]
                or sha256_digest(dispatch_body(contract, intent["correlation"]))
                != intent["dispatch_body_digest"]
            ):
                raise ValueError()
            intent_digest = sha256_digest(_canonical(intent).encode("utf-8"))
            terminal = self._load(key + ".terminal.json")
            if terminal is None:
                return RunLinkSnapshot(
                    request_id, intent["dispatch_id"], intent_digest, "UNKNOWN",
                    "run_link_incomplete", None,
                )
            receipt = RunLinkReceipt.from_json(_canonical(terminal))
            if (
                receipt.request_id != request_id or receipt.dispatch_id != intent["dispatch_id"]
                or receipt.intent_digest != intent_digest
                or receipt.contract_digest != intent["contract_digest"]
            ):
                raise ValueError()
            if receipt.state == "RUN_REGISTERED":
                self._registered_consistent(receipt.run_link, intent, request, contract)
        except (ValueError, TypeError, KeyError):
            raise RunLinkDenied("run_link_record_corrupt") from None
        return RunLinkSnapshot(
            request_id, receipt.dispatch_id, intent_digest, receipt.state,
            receipt.reason, receipt,
        )

    def _registered_consistent(
        self, link: RunLink, intent: dict, request: DispatchRequest, contract: DispatchContract,
    ) -> None:
        claim = self._load(f"run-{link.repository_id}-{link.run_id}.claim")
        expected = RunLink(
            1, intent["dispatch_id"], request.request_id, request.manifest_digest,
            request.registry_digest, request.scope_evidence_digest, contract.repository_id,
            str(contract.repository_owner_id), contract.workflow_id, contract.workflow_path,
            contract.workflow_commit, contract.workflow_digest, contract.trusted_ref,
            link.run_id, 1, contract.gate_environment, contract.environment_id,
            contract.native_policy_digest, contract.oidc_policy_digest, API_VERSION,
            intent["dispatch_body_digest"], link.dispatch_response_digest,
            intent["dispatched_at"], link.registered_at,
            min(request.not_after, intent["dispatched_at"] + contract.max_run_age_seconds),
        )
        if link != expected or claim != {
            "request_id": request.request_id, "dispatch_id": intent["dispatch_id"],
        }:
            raise ValueError("registered link does not match its intent")


def verify_known_run(
    store: RunLinkStore,
    contract: DispatchContract,
    request_id: str,
    transport: TrustedRunLinkTransport,
    *,
    clock: Callable[[], int] | None = None,
) -> KnownRunObservation:
    """Re-read fixed metadata for an already REGISTERED link; never dispatch, search or upgrade."""
    if type(store) is not RunLinkStore or not callable(getattr(transport, "send", None)):
        raise RunLinkDenied("run_link_invalid_inputs")
    _validate(contract)
    snapshot = store.inspect(request_id)
    if snapshot is None or snapshot.state != "RUN_REGISTERED" or snapshot.receipt is None:
        raise RunLinkDenied("run_link_not_registered")
    if snapshot.receipt.contract_digest != contract.digest:
        raise RunLinkDenied("run_link_contract_changed")
    link = snapshot.receipt.run_link
    now = _clock(clock)
    if now < link.registered_at:
        raise RunLinkDenied("run_link_clock_unhealthy")
    if now >= link.expires_at:
        raise RunLinkDenied("run_link_expired")
    route = _route(contract)
    run = _check_run(
        _read(transport, f"{route}/actions/runs/{link.run_id}"), contract, link.run_id,
        link.dispatched_at, now, registration=False,
    )
    checks = {
        "run": run,
        "workflow": _check_workflow(
            _read(transport, f"{route}/actions/workflows/{contract.workflow_id}"), contract,
        ),
        "ref": _check_ref(_read(
            transport, f"{route}/git/ref/heads/{quote(contract.branch, safe='/')}",
        ), contract),
    }
    return KnownRunObservation(
        link.digest, link.run_id, run["status"], run["conclusion"],
        sha256_digest(_canonical(checks).encode("utf-8")), now,
    )
