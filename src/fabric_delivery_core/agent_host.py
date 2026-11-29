"""Private one-shot analysis host; native ready records are operator prerequisites.

No API in this module prepares authority. Local paths and hashes do not prove
host ACLs, native approval provenance, identity or reliable storage.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, fields
import json
import os
from pathlib import Path
import sqlite3
import stat
import threading
import time

from .agent_runtime import (
    AgentRuntimeConfig, AgentRuntimeResult, RuntimeDenied, run_agent_once,
    runtime_worker_digest, _uuid,
)
from .authorization import (
    ApprovalBinding, SQLiteAuthorizationStore, _canonical, _text,
    _SCHEMA as _AUTH_SCHEMA, sha256_digest,
)
from .dispatch import (
    DispatchClaim, DispatchProfile, _APPLICATION_ID as _OUTBOX_ID,
    _dispatch_schema, _validate_schema,
)
from .registry_dispatch import SQLiteRegistryDispatchStore
from .request_registry import (
    RegistryRequest, SQLiteRequestRegistry, _APPLICATION_ID as _REGISTRY_ID,
    _SCHEMA as _REGISTRY_SCHEMA,
)
from .runtime_preflight import _local_drive, _ordinary_path
from .spend import (
    PriceCard, SpendBudget, SQLiteSpendStore, maximum_reservation_units,
    _APPLICATION_ID as _SPEND_ID, _SCHEMA as _SPEND_SCHEMA,
)


_REASONS = frozenset({
    "host_config_invalid", "host_files_unsupported", "host_storage_failed",
    "host_request_denied", "host_not_ready", "host_binding_changed",
    "host_framework_changed", "host_input_changed", "host_bounds_mismatch",
    "host_cancelled", "host_runtime_denied", "host_usage_unknown",
    "host_output_invalid", "host_replay", "host_outcome_unknown",
    "host_completion_ambiguous",
})


class AgentHostDenied(Exception):
    """Closed public error. Private exceptions, paths and identifiers stay private."""

    def __init__(self, reason: str) -> None:
        if reason not in _REASONS:
            raise ValueError("unsupported host reason")
        self.reason = reason
        super().__init__(reason)


def _json(value: str) -> dict:
    def unique(pairs: list[tuple[str, object]]) -> dict:
        result = {}
        for key, item in pairs:
            if key in result:
                raise ValueError("duplicate key")
            result[key] = item
        return result

    def finite(value: str) -> None:
        raise ValueError("nonfinite JSON")

    result = json.loads(value, object_pairs_hook=unique, parse_constant=finite)
    if type(result) is not dict:
        raise ValueError("object required")
    return result


def _path(value: str | Path, *, directory: bool = False) -> tuple[Path, os.stat_result]:
    """Require an existing absolute ordinary local path, never resolve aliases."""
    try:
        if not isinstance(value, (str, Path)) or not Path(value).is_absolute():
            raise ValueError()
        raw = str(value)
        components = raw.replace("\\", "/").split("/")
        if (
            raw.startswith(("\\\\", "//"))
            or any(part in (".", "..") for part in components)
            or any(not part for part in components[1:-1])
            or (raw.endswith(("/", "\\")) and Path(raw) != Path(Path(raw).anchor))
        ):
            raise ValueError()
        path = Path(value)
        if path == Path(path.anchor):
            raise ValueError()
        if directory:
            if not _local_drive(path):
                raise ValueError()
            for candidate in (*reversed(path.parents), path):
                record = candidate.lstat()
                if (
                    not stat.S_ISDIR(record.st_mode)
                    or getattr(record, "st_file_attributes", 0) & 0x400
                ):
                    raise ValueError()
            # Validate lexical Windows device/alias forms without probing a leaf.
            from .runtime_preflight import _WINDOWS_DEVICE
            for part in path.parts[1:]:
                if (
                    part.endswith((" ", ".")) or part in (".", "..")
                    or any(ord(c) < 32 or c in '<>:"|?*' for c in part)
                    or _WINDOWS_DEVICE.match(part.split(".", 1)[0].rstrip(" "))
                ):
                    raise ValueError()
            return path, record
        return _ordinary_path(path)
    except (OSError, ValueError, TypeError):
        raise AgentHostDenied("host_files_unsupported") from None


@dataclass(frozen=True)
class AgentHostConfig:
    """Private exact schema-1 configuration; no authority or trust overrides."""

    installation_id: str
    solution_id: str
    registry_path: str
    authorization_path: str
    spend_path: str
    outbox_path: str
    input_directory: str
    output_directory: str
    runtime: AgentRuntimeConfig
    schema_version: int = 1

    def __post_init__(self) -> None:
        if type(self.schema_version) is not int or self.schema_version != 1:
            raise ValueError("unsupported host version")
        for name in ("installation_id", "solution_id"):
            value = getattr(self, name)
            _text(value, name)
            if len(value) > 1024 or any(ord(c) < 32 for c in value):
                raise ValueError("invalid bounded identifier")
        if type(self.runtime) is not AgentRuntimeConfig:
            raise ValueError("typed runtime required")
        if AgentRuntimeConfig.from_json(self.runtime.to_json()) != self.runtime:
            raise ValueError("invalid runtime")
        for name in (
            "registry_path", "authorization_path", "spend_path", "outbox_path",
            "input_directory", "output_directory",
        ):
            value = getattr(self, name)
            if (
                type(value) is not str or not value or not Path(value).is_absolute()
                or value.startswith(("\\\\", "//"))
                or Path(value) == Path(Path(value).anchor)
                or any(part in (".", "..") for part in value.replace("\\", "/").split("/"))
            ):
                raise ValueError("absolute local path required")

    @classmethod
    def from_json(cls, value: str) -> AgentHostConfig:
        """Parse exact configuration keys, rejecting duplicate/nonfinite values."""
        data = _json(value)
        if set(data) != {field.name for field in fields(cls)}:
            raise ValueError("host configuration keys must match schema 1")
        data["runtime"] = AgentRuntimeConfig.from_json(_canonical(data["runtime"]))
        return cls(**data)

    def to_json(self) -> str:
        return _canonical(asdict(self))


def framework_snapshot_digest() -> str:
    """Bind every sorted actual package Python source name and byte digest."""
    root = Path(__file__).parent
    try:
        sources = []
        for path in sorted(root.rglob("*.py"), key=lambda p: p.relative_to(root).as_posix()):
            checked, _ = _path(path)
            sources.append({
                "path": checked.relative_to(root).as_posix(),
                "digest": sha256_digest(checked.read_bytes()),
            })
        if not sources:
            raise OSError()
        return sha256_digest(_canonical({
            "schema_version": 1, "sources": sources,
        }).encode("utf-8"))
    except Exception:
        raise AgentHostDenied("host_storage_failed") from None


def _ident(record: os.stat_result) -> tuple[int, int]:
    return record.st_dev, record.st_ino


def _validate_files(config: AgentHostConfig) -> tuple[tuple[int, int], ...]:
    """Read-only fixed schema/header checks BEFORE initializing store constructors."""
    if type(config) is not AgentHostConfig:
        raise AgentHostDenied("host_config_invalid")
    try:
        if AgentHostConfig.from_json(config.to_json()) != config:
            raise ValueError()
    except Exception:
        raise AgentHostDenied("host_config_invalid") from None
    files = (
        (config.registry_path, _REGISTRY_ID, 1, _REGISTRY_SCHEMA),
        (config.authorization_path, 0, 1, _AUTH_SCHEMA),
        (config.spend_path, _SPEND_ID, 1, _SPEND_SCHEMA),
        (config.outbox_path, _OUTBOX_ID, 2, _dispatch_schema(registry_bound=True)),
    )
    identities = []
    try:
        for value, application, version, schema in files:
            path, before = _path(value)
            with path.open("rb") as stream:
                header = stream.read(100)
                if (
                    len(header) != 100 or header[:16] != b"SQLite format 3\x00"
                    or header[18:20] != b"\x01\x01"
                ):
                    raise AgentHostDenied("host_files_unsupported")
                if _ident(os.fstat(stream.fileno())) != _ident(before):
                    raise AgentHostDenied("host_files_unsupported")
            if any(Path(str(path) + suffix).exists() for suffix in ("-journal", "-wal", "-shm")):
                raise AgentHostDenied("host_files_unsupported")
            db = sqlite3.connect(
                path.as_uri() + "?mode=ro&immutable=1", uri=True, isolation_level=None,
            )
            try:
                db.execute("PRAGMA query_only=ON")
                if db.execute("PRAGMA journal_mode").fetchone()[0] != "delete":
                    raise AgentHostDenied("host_files_unsupported")
                _validate_schema(db, "main", application, version, schema)
            finally:
                db.close()
            if _ident(_path(path)[1]) != _ident(before):
                raise AgentHostDenied("host_files_unsupported")
            identities.append(_ident(before))
        for value in (config.input_directory, config.output_directory):
            identities.append(_ident(_path(value, directory=True)[1]))
        if len(set(identities)) != 6 or len({item[0] for item in identities}) != 1:
            raise AgentHostDenied("host_files_unsupported")
    except AgentHostDenied:
        raise
    except Exception:
        raise AgentHostDenied("host_files_unsupported") from None
    return tuple(identities)


def _prompt_path(config: AgentHostConfig, request: RegistryRequest) -> Path:
    # Digest algorithm prefix is not a filename component (Windows ADS).
    name = "prompt-" + request.manifest.input_digest.removeprefix("sha256:") + ".txt"
    return Path(config.input_directory) / name


def _prompt_identity(config: AgentHostConfig, request: RegistryRequest) -> tuple[int, ...]:
    record = _path(_prompt_path(config, request))[1]
    return record.st_dev, record.st_ino, record.st_size, record.st_mtime_ns


def _read_prompt(config: AgentHostConfig, request: RegistryRequest) -> bytes:
    path, before = _path(_prompt_path(config, request))
    try:
        descriptor = os.open(path, os.O_RDONLY | getattr(os, "O_BINARY", 0)
                             | getattr(os, "O_NOFOLLOW", 0))
        with os.fdopen(descriptor, "rb") as stream:
            opened = os.fstat(stream.fileno())
            if _ident(opened) != _ident(before):
                raise AgentHostDenied("host_input_changed")
            raw = stream.read(config.runtime.max_input_bytes + 1)
        after = _path(path)[1]
        if (
            (after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns)
            != (opened.st_dev, opened.st_ino, opened.st_size, opened.st_mtime_ns)
            or len(raw) > config.runtime.max_input_bytes
            or sha256_digest(raw) != request.manifest.input_digest
        ):
            raise AgentHostDenied("host_input_changed")
        raw.decode("utf-8", errors="strict")
        return raw
    except AgentHostDenied:
        raise
    except Exception:
        raise AgentHostDenied("host_input_changed") from None


def _typed(value: str, cls: type):
    data = _json(value)
    if set(data) != {field.name for field in fields(cls)}:
        raise AgentHostDenied("host_binding_changed")
    result = cls(**data)
    canonical = result.to_json() if hasattr(result, "to_json") else _canonical(asdict(result))
    if canonical != value:
        raise AgentHostDenied("host_binding_changed")
    return result


class _BoundDispatchStore(SQLiteRegistryDispatchStore):
    """Narrow native-store composition: no host-written ledger SQL.

    Native ``finish`` calls ``_claimed`` inside its common four-file transaction.
    The override adds current-policy and existing grant/price/reservation guards
    in that SAME transaction. An unguarded native mark_unknown is used only for
    ambiguous outcomes; drift must never prevent reservation retention.
    """

    def bind(self, current: RegistryRequest, approval: ApprovalBinding,
             profile: DispatchProfile) -> None:
        self.current, self.approval, self.profile = current, approval, profile

    def _guard(self, db: sqlite3.Connection, row: sqlite3.Row) -> PriceCard:
        current, approval, profile = self.current, self.approval, self.profile
        manifest = current.manifest
        now = self._now()
        snapshot = self.registry._revalidate_in_transaction(db, current, now=now)
        if isinstance(snapshot, str):
            raise AgentHostDenied("host_request_denied")
        grant = self.authorization._request(db, manifest.request_id)
        reservation = db.execute(
            "SELECT * FROM spend.reservations WHERE id=?", (row["reservation_id"],),
        ).fetchone()
        price = db.execute(
            "SELECT * FROM spend.prices WHERE operation=? AND version=?",
            (profile.operation, profile.price_version),
        ).fetchone()
        budget = db.execute(
            "SELECT * FROM spend.budgets WHERE installation=? AND period=?",
            (manifest.installation_id, profile.period),
        ).fetchone()
        if price is None or budget is None or reservation is None:
            raise AgentHostDenied("host_binding_changed")
        card = _typed(price["card"], PriceCard)
        bound_budget = _typed(budget["config"], SpendBudget)
        if (
            grant["state"] != "consumed" or grant["manifest"] != manifest.to_json()
            or grant["digest"] != manifest.digest
            or grant["execution_id"] != row["execution_id"]
            or grant["approval"] != approval.to_json()
            or approval.manifest_digest != manifest.digest
            or approval.control_workflow_digest != manifest.control_workflow_digest
            or row["manifest_digest"] != manifest.digest
            or row["registry_digest"] != current.digest
            or row["approval"] != approval.to_json()
            or row["profile"] != profile.to_json()
            or row["profile_digest"] != profile.digest
            or profile.digest != manifest.execution_profile_digest
            or not grant["consumed_at"] <= now < min(row["deadline"], approval.expires_at)
            or reservation["state"] != "reserved"
            or reservation["installation"] != manifest.installation_id
            or reservation["period"] != profile.period
            or reservation["currency"] != profile.currency
            or reservation["execution_digest"] != row["execution_digest"]
            or reservation["budget_digest"] != profile.budget_digest
            or reservation["price_digest"] != profile.price_digest
            or reservation["operation"] != profile.operation
            or reservation["price_version"] != profile.price_version
            or reservation["max_tokens"] != profile.max_tokens
            or reservation["max_calls"] != profile.max_calls
            or not reservation["created_at"] <= now < reservation["deadline"]
            or reservation["reserved"] != maximum_reservation_units(
                card, profile.max_tokens, profile.max_calls)
            or card.digest != price["digest"] or card.digest != profile.price_digest
            or (card.operation, card.version, card.currency)
            != (profile.operation, profile.price_version, profile.currency)
            or not card.valid_from <= now < card.valid_until
            or bound_budget.digest != budget["digest"]
            or bound_budget.digest != profile.budget_digest
            or (bound_budget.installation_id, bound_budget.period, bound_budget.currency)
            != (manifest.installation_id, profile.period, profile.currency)
            or db.execute(
                "SELECT 1 FROM spend.freezes WHERE installation=?",
                (manifest.installation_id,),
            ).fetchone()
        ):
            raise AgentHostDenied("host_binding_changed")
        return card

    def _claimed(self, db: sqlite3.Connection, claim: DispatchClaim) -> sqlite3.Row:
        row = super()._claimed(db, claim)
        self._guard(db, row)
        if _validate_files(self.config) != self.identities:
            raise AgentHostDenied("host_binding_changed")
        if _read_prompt(self.config, self.current) != self.prompt:
            raise AgentHostDenied("host_input_changed")
        if _prompt_identity(self.config, self.current) != self.prompt_identity:
            raise AgentHostDenied("host_input_changed")
        if self.current.manifest.framework_digest != framework_snapshot_digest():
            raise AgentHostDenied("host_framework_changed")
        if self.profile.worker_digest != runtime_worker_digest(self.config.runtime):
            raise AgentHostDenied("host_binding_changed")
        if self.cancellation is not None and self.cancellation.is_set():
            raise AgentHostDenied("host_cancelled")
        if self._now() < row["claimed_at"]:
            raise AgentHostDenied("host_binding_changed")
        return row

    def check(self, claim: DispatchClaim | None = None) -> PriceCard:
        with self._transaction() as db:
            row = (
                super()._claimed(db, claim) if claim is not None
                else self._job(db, self.current.manifest.request_id)
            )
            return self._guard(db, row)

    def mark_unknown(self, claim: DispatchClaim) -> None:
        # Native method, native claim check; do not run policy guards here.
        view = object.__new__(SQLiteRegistryDispatchStore)
        view.__dict__.update(self.__dict__)
        SQLiteRegistryDispatchStore.mark_unknown(view, claim)


def _write_exclusive(path: Path, data: bytes) -> None:
    """Create immutable private bytes exclusively; fsync file and local directory."""
    try:
        _path(path.parent, directory=True)
        descriptor = os.open(
            path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0), 0o600,
        )
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        # Windows does not expose directory fsync through Python. The selected
        # host must supply durable directory-entry semantics as a prerequisite.
        if os.name != "nt":
            descriptor = os.open(path.parent, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
            try:
                os.fsync(descriptor)
            finally:
                os.close(descriptor)
        if path.read_bytes() != data:
            raise OSError()
        _path(path)
    except FileExistsError:
        raise AgentHostDenied("host_replay") from None
    except Exception:
        raise AgentHostDenied("host_storage_failed") from None


@dataclass(frozen=True)
class AgentHostResult:
    """Private confirmed completion. Never serialize this value in public CLI output."""

    request_id: str
    execution_id: str
    claim_id: str
    proposal_path: Path
    proposal_digest: str
    receipt_path: Path
    actual_units: int
    input_tokens: int
    output_tokens: int
    total_tokens: int
    actual_calls: int = 1
    status: str = "succeeded"
    schema_version: int = 1


def _validated_result(result: AgentRuntimeResult, config: AgentHostConfig,
                      profile: DispatchProfile) -> None:
    if type(result) is not AgentRuntimeResult:
        raise AgentHostDenied("host_usage_unknown")
    for name in ("input_tokens", "output_tokens", "total_tokens"):
        value = getattr(result, name)
        if type(value) is not int or not 1 <= value <= 2**63 - 1:
            raise AgentHostDenied("host_usage_unknown")
    if (
        result.total_tokens != result.input_tokens + result.output_tokens
        or result.total_tokens > profile.max_tokens
        or result.output_tokens > config.runtime.max_output_tokens
    ):
        raise AgentHostDenied("host_usage_unknown")
    if not isinstance(result.text, str) or not result.text.strip():
        raise AgentHostDenied("host_output_invalid")
    if len(result.text.encode("utf-8")) > config.runtime.max_output_bytes:
        raise AgentHostDenied("host_output_invalid")
    packet = {name: getattr(result, name) for name in (
        "text", "input_tokens", "output_tokens", "total_tokens",
    )}
    if result.result_digest != sha256_digest(_canonical(packet).encode("utf-8")):
        raise AgentHostDenied("host_output_invalid")


def run_private_analysis_once(
    config: AgentHostConfig, request_id: str, *,
    cancellation: threading.Event | None = None,
) -> AgentHostResult:
    """Claim one existing READY request, call the fixed runtime, commit exact usage.

    READY already means a consumed grant and a reserved maximum. A successful
    claim burns the attempt even before runtime launch. Failures after claim are
    unknown (or explicitly ambiguous when terminal storage already committed).
    No reset, retry, adoption, grant creation or refund is provided.
    """
    claim = None
    claim_attempted = False
    store = None
    finishing = False
    try:
        _text(request_id, "request_id")
        if len(request_id) > 1024 or any(ord(c) < 32 for c in request_id):
            raise AgentHostDenied("host_request_denied")
        if cancellation is not None and not isinstance(cancellation, threading.Event):
            raise AgentHostDenied("host_config_invalid")
        identities = _validate_files(config)
        registry = SQLiteRequestRegistry(config.registry_path)
        authorization = SQLiteAuthorizationStore(config.authorization_path)
        spend = SQLiteSpendStore(config.spend_path)
        store = _BoundDispatchStore(config.outbox_path, registry, authorization, spend)
        if _validate_files(config) != identities:
            raise AgentHostDenied("host_binding_changed")
        current = registry.inspect(request_id).request
        manifest = current.manifest
        if (manifest.installation_id, manifest.solution_id) != (
            config.installation_id, config.solution_id,
        ):
            raise AgentHostDenied("host_binding_changed")
        if manifest.action != "analyze" or set(manifest.permitted_effects) != {
            "model:invoke", "private:result",
        }:
            raise AgentHostDenied("host_request_denied")
        row = store.receipt(request_id)
        if row["state"] != "ready":
            raise AgentHostDenied("host_not_ready")
        # Native consumption/claim APIs generate canonical UUID execution IDs.
        # Validate those native IDs before deriving private artifact filenames;
        # never let a corrupt row become a path/ADS selector.
        try:
            _uuid(row["execution_id"], "execution_id")
        except ValueError:
            raise AgentHostDenied("host_binding_changed") from None
        approval = _typed(row["approval"], ApprovalBinding)
        profile = _typed(row["profile"], DispatchProfile)
        store.bind(current, approval, profile)
        registry.revalidate(current)
        if manifest.framework_digest != framework_snapshot_digest():
            raise AgentHostDenied("host_framework_changed")
        if profile.worker_digest != runtime_worker_digest(config.runtime):
            raise AgentHostDenied("host_binding_changed")
        if (
            profile.max_calls != 1 or profile.max_runtime_seconds > 1800
            or config.runtime.max_output_tokens > profile.max_tokens
        ):
            raise AgentHostDenied("host_bounds_mismatch")
        prompt_identity = _prompt_identity(config, current)
        raw = _read_prompt(config, current)
        if _prompt_identity(config, current) != prompt_identity:
            raise AgentHostDenied("host_input_changed")
        if len(config.runtime.instructions.encode("utf-8")) + len(raw) > config.runtime.max_input_bytes:
            raise AgentHostDenied("host_bounds_mismatch")
        store.check()
        if cancellation is not None and cancellation.is_set():
            raise AgentHostDenied("host_cancelled")
        store.config, store.identities, store.prompt = config, identities, raw
        store.prompt_identity = prompt_identity
        store.cancellation = cancellation
        claim_attempted = True
        claim = store.claim(current, approval, profile)
        try:
            _uuid(claim.execution_id, "execution_id")
            _uuid(claim.claim_id, "claim_id")
        except ValueError:
            raise AgentHostDenied("host_binding_changed") from None
        directory = Path(config.output_directory)
        prefix = directory / ("host-" + claim.execution_id)
        binding = {
            "schema_version": 1, "request_id": claim.request_id,
            "execution_id": claim.execution_id, "claim_id": claim.claim_id,
            "manifest_digest": manifest.digest, "profile_digest": profile.digest,
            "framework_digest": manifest.framework_digest,
        }
        _write_exclusive(Path(str(prefix) + ".intent.json"), _canonical(binding).encode("utf-8"))

        def recheck() -> PriceCard:
            if _validate_files(config) != identities:
                raise AgentHostDenied("host_binding_changed")
            registry.revalidate(current)
            if _read_prompt(config, current) != raw:
                raise AgentHostDenied("host_input_changed")
            if _prompt_identity(config, current) != prompt_identity:
                raise AgentHostDenied("host_input_changed")
            if manifest.framework_digest != framework_snapshot_digest():
                raise AgentHostDenied("host_framework_changed")
            if profile.worker_digest != runtime_worker_digest(config.runtime):
                raise AgentHostDenied("host_binding_changed")
            if cancellation is not None and cancellation.is_set():
                raise AgentHostDenied("host_cancelled")
            if time.time() >= claim.deadline:
                raise AgentHostDenied("host_binding_changed")
            return store.check(claim)

        recheck()
        result = run_agent_once(
            manifest, profile, claim, config.runtime, raw.decode("utf-8"),
            private_directory=directory, cancellation=cancellation,
        )
        _validated_result(result, config, profile)
        card = recheck()
        actual_units = maximum_reservation_units(card, result.total_tokens, 1)
        proposal_path = Path(str(prefix) + ".proposal.json")
        proposal = _canonical({
            **binding, "untrusted": True, "requires_human_approval": True,
            "kind": "analysis_proposal", "text": result.text,
            "runtime_result_digest": result.result_digest,
        }).encode("utf-8")
        proposal_digest = sha256_digest(proposal)
        _write_exclusive(proposal_path, proposal)
        # Proposal is NOT success-shaped: only the exclusive receipt records
        # terminal confirmation. Verify exactly persisted bytes before finish.
        recheck()
        if proposal_path.read_bytes() != proposal:
            raise AgentHostDenied("host_output_invalid")
        finishing = True
        store.finish(
            claim, succeeded=True, result_digest=proposal_digest,
            actual_units=actual_units, actual_tokens=result.total_tokens, actual_calls=1,
        )
        committed = store.receipt(request_id)
        if (
            committed["state"] != "succeeded"
            or committed["result_digest"] != proposal_digest
            or committed["execution_id"] != claim.execution_id
            or committed["claim_id"] != claim.claim_id
        ):
            raise AgentHostDenied("host_completion_ambiguous")
        receipt_path = Path(str(prefix) + ".receipt.json")
        _write_exclusive(receipt_path, _canonical({
            **binding, "status": "succeeded", "proposal_digest": proposal_digest,
            "committed_job": committed, "actual_units": actual_units,
            "input_tokens": result.input_tokens, "output_tokens": result.output_tokens,
            "total_tokens": result.total_tokens, "actual_calls": 1,
        }).encode("utf-8"))
        return AgentHostResult(
            request_id, claim.execution_id, claim.claim_id, proposal_path,
            proposal_digest, receipt_path, actual_units, result.input_tokens,
            result.output_tokens, result.total_tokens,
        )
    except BaseException as exc:
        if claim is not None and store is not None:
            # Read failure/terminal state after finish is not safe to interpret
            # as rollback. Report explicit reconciliation, never rerun.
            if finishing:
                try:
                    row = store.receipt(request_id)
                except Exception:
                    raise AgentHostDenied("host_completion_ambiguous") from None
                if row["state"] != "claimed":
                    raise AgentHostDenied("host_completion_ambiguous") from None
            try:
                store.mark_unknown(claim)
            except Exception:
                raise AgentHostDenied("host_completion_ambiguous") from None
            reason = exc.reason if isinstance(exc, AgentHostDenied) else (
                "host_runtime_denied" if isinstance(exc, RuntimeDenied)
                else "host_outcome_unknown"
            )
            raise AgentHostDenied(reason) from None
        if isinstance(exc, AgentHostDenied):
            raise AgentHostDenied(exc.reason) from None
        if claim_attempted:
            try:
                row = store.receipt(request_id)
            except Exception:
                raise AgentHostDenied("host_completion_ambiguous") from None
            if row["state"] == "claimed":
                raise AgentHostDenied("host_completion_ambiguous") from None
        raise AgentHostDenied("host_request_denied") from None
