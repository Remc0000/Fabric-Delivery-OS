"""Private observation correlation, never native approval or execution authority.

The host must authenticate private inputs, verifier transports and the external
issuer independently. Python objects and metadata do not prove their provenance.
This separate fifth database is not part of the four-ledger enqueue transaction.
"""

from __future__ import annotations

from contextlib import contextmanager
from dataclasses import asdict, dataclass, fields
import json
import os
from pathlib import Path
import re
import sqlite3
import stat
import time
from typing import TYPE_CHECKING, Callable, Iterator
from uuid import UUID

from .authorization import (
    AuthorizationDenied, ExecutionReceipt, _canonical, _digest, _timestamp,
    sha256_digest,
)
from .dispatch import DispatchDenied, _validate_schema
from .request_registry import RegistryDenied, RegistryRequest, SQLiteRequestRegistry

if TYPE_CHECKING:
    from .github_approval import (
        GitHubNativeApprovalVerifier, NativeApprovalEvidence, NativeApprovalPolicy,
        RegisteredControlRun,
    )
    from .github_oidc import GitHubOidcEvidence, GitHubOidcPolicy, GitHubOidcVerifier


_APPLICATION_ID = 0x46444252
_REASONS = frozenset({
    "broker_invalid_inputs", "broker_scope_unsupported", "broker_binding_mismatch",
    "broker_registration_reused", "broker_registration_unavailable",
    "broker_registry_denied", "broker_not_valid", "broker_not_registered",
    "broker_not_observed", "broker_policy_changed", "broker_evidence_invalid",
    "broker_evidence_changed", "broker_token_replayed", "broker_verification_denied",
    "broker_completion_unknown", "broker_interrupted", "broker_record_corrupt",
    "broker_file_unavailable", "broker_files_unsupported", "broker_files_aliased",
    "broker_file_replaced", "broker_filesystem_mismatch", "broker_schema_unsupported",
    "broker_storage_unavailable", "broker_journal_unsupported",
    "broker_authorization_unsupported", "broker_approval_mismatch",
    "broker_coordinator_mismatch",
})
_BLOCKERS = (
    "administrative_bypass_unverified",
    "federation_unverified",
    "reviewer_credential_provenance_unverified",
    "private_request_claim_unsupported",
    "native_review_grant_integration_unverified",
    "github_app_provenance_unverified",
    "live_installation_federation_unproven",
)
_SCHEMA = {
    "approval_runs": """CREATE TABLE approval_runs (
        request_id TEXT PRIMARY KEY, registration TEXT NOT NULL,
        registration_digest TEXT NOT NULL UNIQUE, registry_digest TEXT NOT NULL,
        repository_id INTEGER NOT NULL, run_id INTEGER NOT NULL,
        run_attempt INTEGER NOT NULL CHECK(run_attempt=1),
        state TEXT NOT NULL CHECK(state IN
            ('registered','evaluating','observed','denied','preparing','prepared','unknown')),
        observation TEXT, observation_digest TEXT,
        token_digest TEXT UNIQUE, token_id_digest TEXT UNIQUE,
        reason TEXT, receipt TEXT, receipt_digest TEXT,
        UNIQUE(repository_id,run_id,run_attempt)
    )""",
}


class ApprovalBrokerDenied(Exception):
    """Closed sanitized failure; never include paths, tokens or provider errors."""

    def __init__(self, reason: str) -> None:
        self.reason = reason if type(reason) is str and reason in _REASONS else "broker_invalid_inputs"
        super().__init__(self.reason)


def _unique(pairs: list[tuple[str, object]]) -> dict:
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate broker key")
        result[key] = value
    return result


def _constant(_: str) -> None:
    raise ValueError("nonfinite broker JSON")


def _object(value: object, keys: set[str]) -> dict:
    if type(value) is not dict or set(value) != keys:
        raise ValueError("broker keys must match the exact schema")
    return value


def _load(value: str, keys: set[str]) -> dict:
    if type(value) is not str or len(value) > 262144:
        raise ValueError("bounded broker JSON text required")
    return _object(
        json.loads(value, object_pairs_hook=_unique, parse_constant=_constant), keys,
    )


def _record(value: object, cls: type) -> object:
    data = _object(value, {item.name for item in fields(cls)})
    if cls.__name__ == "NativeApprovalPolicy":
        if type(data["human_reviewer_ids"]) is not list:
            raise ValueError("reviewer IDs must be a JSON array")
        data = dict(data, human_reviewer_ids=tuple(data["human_reviewer_ids"]))
    return cls(**data)


def _positive(value: object) -> None:
    if type(value) is not int or not 1 <= value <= 2**63 - 1:
        raise ValueError("positive signed-64-bit identity required")


def _uuid(value: object) -> None:
    if type(value) is not str:
        raise ValueError("canonical UUID4 required")
    parsed = UUID(value)
    if parsed.version != 4 or str(parsed) != value:
        raise ValueError("canonical UUID4 required")


def _analysis(request: RegistryRequest) -> None:
    if type(request) is not RegistryRequest:
        raise ApprovalBrokerDenied("broker_invalid_inputs")
    try:
        if RegistryRequest.from_json(request.to_json()) != request:
            raise ValueError()
    except (ValueError, TypeError, RecursionError, OverflowError):
        raise ApprovalBrokerDenied("broker_invalid_inputs") from None
    manifest = request.manifest
    if (
        manifest.action != "analyze" or manifest.environment is not None
        or manifest.artifact_digest is not None
        or set(manifest.permitted_effects) != {"model:invoke", "private:result"}
    ):
        raise ApprovalBrokerDenied("broker_scope_unsupported")


@dataclass(frozen=True)
class ApprovalRunRegistration:
    """Immutable private request/run/policy association, not dispatch proof."""

    request: RegistryRequest
    control_run: RegisteredControlRun
    native_policy: NativeApprovalPolicy
    oidc_policy: GitHubOidcPolicy
    schema_version: int = 1

    def __post_init__(self) -> None:
        # Optional HTTP/JWT dependencies are loaded only for explicit use.
        from .github_approval import NativeApprovalPolicy, RegisteredControlRun
        from .github_oidc import GitHubOidcPolicy

        if type(self.schema_version) is not int or self.schema_version != 1:
            raise ValueError("unsupported broker registration version")
        _analysis(self.request)
        for value, cls in (
            (self.control_run, RegisteredControlRun),
            (self.native_policy, NativeApprovalPolicy),
            (self.oidc_policy, GitHubOidcPolicy),
        ):
            if type(value) is not cls or cls(**asdict(value)) != value:
                raise ValueError("exact typed private run and policies required")
        manifest, run, native, oidc = (
            self.request.manifest, self.control_run, self.native_policy, self.oidc_policy,
        )
        for name in ("repository_id", "run_id", "run_attempt"):
            _positive(getattr(run, name))
        for name in (
            "repository_id", "workflow_id", "environment_id",
            "required_reviewers_rule_id", "deployment_branch_policy_id",
        ):
            _positive(getattr(native, name))
        for reviewer in native.human_reviewer_ids:
            _positive(reviewer)
        if (
            run.request_id != manifest.request_id or run.manifest_digest != manifest.digest
            or run.policy_snapshot_digest != native.digest
            or run.repository_id != native.repository_id or run.run_attempt != 1
            or oidc.native_policy_digest != native.digest
            or (manifest.installation_id, manifest.solution_id, manifest.action, manifest.environment)
            != (native.installation_id, native.solution_id, native.action, native.target_environment)
            or manifest.policy_digest != native.policy_digest
            or manifest.control_workflow_digest != native.workflow_digest
            or not manifest.created_at <= run.dispatched_at < manifest.expires_at
            or native.environment_updated_at > run.dispatched_at
        ):
            raise ApprovalBrokerDenied("broker_binding_mismatch")

    def to_json(self) -> str:
        return _canonical(asdict(self))

    @classmethod
    def from_json(cls, value: str) -> ApprovalRunRegistration:
        from .github_approval import NativeApprovalPolicy, RegisteredControlRun
        from .github_oidc import GitHubOidcPolicy

        data = _load(value, {item.name for item in fields(cls)})
        return cls(
            RegistryRequest.from_json(_canonical(data["request"])),
            _record(data["control_run"], RegisteredControlRun),
            _record(data["native_policy"], NativeApprovalPolicy),
            _record(data["oidc_policy"], GitHubOidcPolicy),
            data["schema_version"],
        )

    @property
    def digest(self) -> str:
        return sha256_digest(self.to_json().encode("utf-8"))


def _evidence(native: object, oidc: object) -> None:
    from .github_approval import NativeApprovalEvidence
    from .github_oidc import GitHubOidcEvidence

    if type(native) is not NativeApprovalEvidence or type(oidc) is not GitHubOidcEvidence:
        raise ValueError("exact typed observations required")
    # Neither original evidence class validates construction. Validate every field.
    _uuid(native.request_id)
    for record in (native, oidc):
        for item in fields(record):
            value = getattr(record, item.name)
            if item.name.endswith("_digest"):
                _digest(value, item.name)
            elif item.name in {"observed_at", "expires_at", "issued_at", "not_before"}:
                _timestamp(value, item.name)
            elif item.name in {
                "repository_id", "run_id", "run_attempt", "environment_id", "reviewer_id",
            }:
                _positive(value)
        if record.run_attempt != 1 or record.observed_at >= record.expires_at:
            raise ValueError("unsupported or expired observation")
    if (
        type(oidc.repository_owner_id) is not str
        or re.fullmatch(r"[1-9][0-9]{0,19}", oidc.repository_owner_id) is None
        or not oidc.issued_at <= oidc.observed_at < oidc.expires_at
        or not oidc.not_before <= oidc.observed_at
        or oidc.not_before >= oidc.expires_at
        or (native.manifest_digest, native.repository_id, native.run_id, native.run_attempt,
            native.policy_snapshot_digest)
        != (oidc.manifest_digest, oidc.repository_id, oidc.run_id, oidc.run_attempt,
            oidc.native_policy_digest)
        or native.execution_blockers != _BLOCKERS[:3]
        or tuple(dict.fromkeys(native.execution_blockers + oidc.execution_blockers)) != _BLOCKERS
    ):
        raise ValueError("inconsistent native and workload observations")


@dataclass(frozen=True)
class JoinedApprovalObservation:
    """Private correlation retaining original observations and ALL live blockers."""

    registry_digest: str
    registration_digest: str
    native_evidence: NativeApprovalEvidence
    oidc_evidence: GitHubOidcEvidence
    observed_at: int
    expires_at: int
    schema_version: int = 1

    def __post_init__(self) -> None:
        if type(self.schema_version) is not int or self.schema_version != 1:
            raise ValueError("unsupported joined observation version")
        _digest(self.registry_digest, "registry_digest")
        _digest(self.registration_digest, "registration_digest")
        _evidence(self.native_evidence, self.oidc_evidence)
        _timestamp(self.observed_at, "observed_at")
        _timestamp(self.expires_at, "expires_at")
        if (
            not max(self.native_evidence.observed_at, self.oidc_evidence.observed_at)
            <= self.observed_at < self.expires_at
            or self.expires_at > min(self.native_evidence.expires_at, self.oidc_evidence.expires_at)
        ):
            raise ValueError("joined observation time bounds invalid")

    @property
    def execution_enabled(self) -> bool:
        return False

    @property
    def execution_blockers(self) -> tuple[str, ...]:
        return _BLOCKERS

    def to_approval_binding(self) -> object:
        raise ApprovalBrokerDenied("broker_authorization_unsupported")

    def to_json(self) -> str:
        return _canonical(dict(
            asdict(self), execution_enabled=False, execution_blockers=list(_BLOCKERS),
        ))

    @classmethod
    def from_json(cls, value: str) -> JoinedApprovalObservation:
        from .github_approval import NativeApprovalEvidence
        from .github_oidc import GitHubOidcEvidence

        data = _load(value, {item.name for item in fields(cls)} | {
            "execution_enabled", "execution_blockers",
        })
        if data.pop("execution_enabled") is not False or data.pop("execution_blockers") != list(_BLOCKERS):
            raise ValueError("execution remains unsupported")
        data["native_evidence"] = _record(data["native_evidence"], NativeApprovalEvidence)
        data["oidc_evidence"] = _record(data["oidc_evidence"], GitHubOidcEvidence)
        return cls(**data)

    @property
    def digest(self) -> str:
        return sha256_digest(self.to_json().encode("utf-8"))


def _bound_observation(
    registration: ApprovalRunRegistration, observation: JoinedApprovalObservation,
) -> None:
    from .github_oidc import RegisteredOidcRequest

    manifest, run, native, oidc = (
        registration.request.manifest, registration.control_run,
        registration.native_policy, registration.oidc_policy,
    )
    n, o = observation.native_evidence, observation.oidc_evidence
    if (
        observation.registration_digest != registration.digest
        or observation.registry_digest != registration.request.digest
        or n.request_id != manifest.request_id or n.manifest_digest != manifest.digest
        or n.registration_digest != run.digest
        or n.policy_snapshot_digest != native.digest
        or (n.repository_id, n.run_id, n.run_attempt, n.environment_id)
        != (run.repository_id, run.run_id, 1, native.environment_id)
        or n.reviewer_id not in native.human_reviewer_ids
        or o.registration_digest != RegisteredOidcRequest(run, oidc.digest).digest
        or o.oidc_policy_digest != oidc.digest or o.native_policy_digest != native.digest
        or o.repository_owner_id != oidc.repository_owner_id
        or not run.dispatched_at <= min(n.observed_at, o.issued_at, o.observed_at)
        or n.expires_at > min(manifest.expires_at, n.observed_at + native.evidence_ttl_seconds)
        or observation.expires_at > manifest.expires_at
        or observation.expires_at > run.dispatched_at + native.max_run_age_seconds
        or observation.expires_at > o.issued_at + oidc.max_token_age_seconds
        or o.expires_at - o.issued_at > oidc.max_lifetime_seconds
        or o.observed_at - o.issued_at > oidc.max_token_age_seconds
        or observation.observed_at - o.issued_at > oidc.max_token_age_seconds
        or observation.observed_at >= run.dispatched_at + native.max_run_age_seconds
    ):
        raise ApprovalBrokerDenied("broker_evidence_invalid")


@dataclass(frozen=True)
class ApprovalBrokerSnapshot:
    """Read-only last-recorded private metadata, not readiness or authority."""

    registration: ApprovalRunRegistration
    state: str
    observation: JoinedApprovalObservation | None
    reason: str | None
    receipt: ExecutionReceipt | None


def _local_path(value: str | Path, *, existing: bool = True) -> Path:
    """Refuse aliases/reparse points and network/device paths without normalizing them away."""
    if not isinstance(value, (str, Path)) or not str(value):
        raise ApprovalBrokerDenied("broker_files_unsupported")
    raw = str(value)
    path = Path(value)
    if (
        not path.is_absolute() or raw.startswith(("\\\\", "//"))
        or str(path) in {path.anchor, ":memory:"}
        or any(part in {".", ".."} for part in raw.replace("\\", "/").split("/"))
    ):
        raise ApprovalBrokerDenied("broker_files_unsupported")
    if os.name == "nt":
        import ctypes

        if (
            len(path.drive) != 2 or path.drive[1] != ":"
            or ctypes.windll.kernel32.GetDriveTypeW(path.anchor) != 3
            or any(
                part.endswith((" ", ".")) or ":" in part
                or re.fullmatch(r"(?i)(con|prn|aux|nul|com[1-9]|lpt[1-9])(?:\..*)?", part)
                for part in path.parts[1:]
            )
        ):
            raise ApprovalBrokerDenied("broker_files_unsupported")
    elif os.name == "posix" and Path("/proc/self/mountinfo").is_file():
        # Do not mistake a normal-looking absolute path on NFS/CIFS/FUSE or an
        # in-memory mount for a supported durable local file.
        try:
            candidates = []
            for line in Path("/proc/self/mountinfo").read_text(encoding="utf-8").splitlines():
                left, right = line.split(" - ", 1)
                mount = Path(re.sub(
                    r"\\([0-7]{3})", lambda match: chr(int(match[1], 8)), left.split()[4],
                ))
                if path == mount or mount in path.parents:
                    candidates.append((len(mount.parts), right.split()[0]))
            if not candidates or max(candidates)[1] not in {"ext2", "ext3", "ext4", "xfs", "btrfs", "zfs", "ufs"}:
                raise ApprovalBrokerDenied("broker_files_unsupported")
        except (OSError, ValueError, IndexError):
            raise ApprovalBrokerDenied("broker_files_unsupported") from None
    try:
        for item in (*reversed(path.parents), path):
            if item == path and not existing:
                continue
            record = item.lstat()
            if stat.S_ISLNK(record.st_mode) or getattr(record, "st_file_attributes", 0) & 0x400:
                raise ApprovalBrokerDenied("broker_files_unsupported")
            if item != path and not stat.S_ISDIR(record.st_mode):
                raise ApprovalBrokerDenied("broker_files_unsupported")
            if item == path and (
                not stat.S_ISREG(record.st_mode) or record.st_nlink != 1
            ):
                raise ApprovalBrokerDenied("broker_files_unsupported")
        if os.path.normcase(str(path.resolve(strict=existing))) != os.path.normcase(str(path)):
            raise ApprovalBrokerDenied("broker_files_unsupported")
    except (OSError, ValueError):
        raise ApprovalBrokerDenied("broker_file_unavailable") from None
    return path


def _file_identity(path: Path) -> tuple[int, int]:
    _local_path(path)
    try:
        record = path.stat()
    except OSError:
        raise ApprovalBrokerDenied("broker_file_unavailable") from None
    return record.st_dev, record.st_ino


class _HashedReads:
    """Keep only digests in memory; never retain API bodies or credential values."""

    def __init__(self, client: object) -> None:
        self.client = client
        self.reads: list[str] = []

    def get(self, path: str, *, params: dict | None = None) -> object:
        result = self.client.get(path, params=params)
        payload = json.dumps(
            [path, params, result], sort_keys=True, separators=(",", ":"),
            ensure_ascii=True, allow_nan=False,
        )
        self.reads.append(sha256_digest(payload.encode("utf-8")))
        return result


def _native_read(
    verifier: GitHubNativeApprovalVerifier, registration: ApprovalRunRegistration,
) -> tuple[NativeApprovalEvidence, tuple[str, ...] | None]:
    from .github_approval import GitHubNativeApprovalVerifier

    if type(verifier) is GitHubNativeApprovalVerifier:
        # A fresh instance avoids mutating a shared verifier/client. The original
        # verifier's fixed implementation and trusted transport/clock are retained.
        reads = _HashedReads(verifier._client)
        reader = GitHubNativeApprovalVerifier(reads, clock=verifier._clock)
        result = reader.verify(
            registration.request.manifest, registration.control_run, registration.native_policy,
        )
        return result, tuple(reads.reads)
    result = verifier.verify(
        registration.request.manifest, registration.control_run, registration.native_policy,
    )
    return result, None


class SQLiteApprovalBrokerStore:
    """Trusted-only one-attempt local correlation, with exclusive explicit creation.

    File ACLs, authentic callbacks/private inputs, storage durability and historical
    rollback protection remain installation prerequisites, not Python guarantees.
    Existing foreign/empty/incomplete databases are NEVER initialized or adopted.
    """

    def __init__(
        self, path: str | Path, registry: SQLiteRequestRegistry, *,
        create: bool = False, clock: Callable[[], int] | None = None,
    ) -> None:
        if (
            type(registry) is not SQLiteRequestRegistry or type(create) is not bool
            or (clock is not None and not callable(clock))
        ):
            raise ApprovalBrokerDenied("broker_invalid_inputs")
        self.registry = registry
        self._clock = clock or (lambda: time.time_ns() // 1_000_000_000)
        self.path = _local_path(path, existing=not create)
        registry_path = _local_path(registry.path)
        # Validate the existing registry before any new-file effects.
        try:
            registry._check_identity()
            with registry._transaction():
                pass
        except RegistryDenied:
            raise ApprovalBrokerDenied("broker_registry_denied") from None
        self._registry_identity = _file_identity(registry_path)
        if os.path.normcase(str(self.path)) == os.path.normcase(str(registry_path)):
            raise ApprovalBrokerDenied("broker_files_aliased")
        try:
            parent_device = self.path.parent.stat().st_dev
        except OSError:
            raise ApprovalBrokerDenied("broker_file_unavailable") from None
        if parent_device != self._registry_identity[0]:
            raise ApprovalBrokerDenied("broker_filesystem_mismatch")
        if create:
            try:
                descriptor = os.open(self.path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
                try:
                    os.fsync(descriptor)
                finally:
                    os.close(descriptor)
            except OSError:
                raise ApprovalBrokerDenied("broker_file_unavailable") from None
        self._identity = _file_identity(self.path)
        if self._identity == self._registry_identity:
            raise ApprovalBrokerDenied("broker_files_aliased")
        with self._transaction(initialize=create):
            pass

    def _now(self) -> int:
        try:
            value = self._clock()
            _timestamp(value, "clock")
        except Exception:
            # This is a trusted callback boundary, not an error/logging sink.
            # Never expose arbitrary clock exception text or private context.
            raise ApprovalBrokerDenied("broker_invalid_inputs") from None
        return value

    def _check_identities(self) -> None:
        try:
            self.registry._check_identity()
        except RegistryDenied:
            raise ApprovalBrokerDenied("broker_file_replaced") from None
        if (
            _file_identity(self.path) != self._identity
            or _file_identity(self.registry.path) != self._registry_identity
        ):
            raise ApprovalBrokerDenied("broker_file_replaced")

    @contextmanager
    def _transaction(self, *, initialize: bool = False) -> Iterator[sqlite3.Connection]:
        self._check_identities()
        try:
            db = sqlite3.connect(
                self.path.as_uri() + "?mode=rw", uri=True, timeout=30, isolation_level=None,
            )
        except sqlite3.Error:
            raise ApprovalBrokerDenied("broker_storage_unavailable") from None
        db.row_factory = sqlite3.Row
        try:
            if db.execute("PRAGMA journal_mode").fetchone()[0] != "delete":
                raise ApprovalBrokerDenied("broker_journal_unsupported")
            db.execute("PRAGMA synchronous=FULL")
            db.execute("BEGIN IMMEDIATE")
            self._check_identities()
            if initialize:
                if (
                    db.execute("PRAGMA application_id").fetchone()[0] != 0
                    or db.execute("PRAGMA user_version").fetchone()[0] != 0
                    or db.execute("SELECT 1 FROM sqlite_master").fetchone() is not None
                ):
                    raise ApprovalBrokerDenied("broker_schema_unsupported")
                for statement in _SCHEMA.values():
                    db.execute(statement)
                db.execute(f"PRAGMA application_id={_APPLICATION_ID}")
                db.execute("PRAGMA user_version=1")
            try:
                _validate_schema(db, "main", _APPLICATION_ID, 1, _SCHEMA)
            except DispatchDenied:
                raise ApprovalBrokerDenied("broker_schema_unsupported") from None
            yield db
            self._check_identities()
            db.commit()
        except sqlite3.Error:
            db.rollback()
            raise ApprovalBrokerDenied("broker_storage_unavailable") from None
        except BaseException:
            db.rollback()
            raise
        finally:
            db.close()

    def _revalidate(self, current: RegistryRequest, registration: ApprovalRunRegistration | None = None) -> int:
        _analysis(current)
        self._check_identities()
        now = self._now()
        try:
            with self.registry._transaction() as db:
                result = self.registry._revalidate_in_transaction(db, current, now=now)
                policy = self.registry._current(
                    db, current.manifest.installation_id, current.manifest.solution_id,
                )
        except RegistryDenied:
            raise ApprovalBrokerDenied("broker_registry_denied") from None
        if isinstance(result, str):
            raise ApprovalBrokerDenied("broker_registry_denied")
        if result.state != "proposed" or result.request.digest != current.digest:
            raise ApprovalBrokerDenied("broker_binding_mismatch")
        if registration is not None:
            if registration.request.digest != current.digest:
                raise ApprovalBrokerDenied("broker_binding_mismatch")
            if not (
                current.manifest.created_at <= registration.control_run.dispatched_at <= now
                < current.manifest.expires_at
                and now < registration.control_run.dispatched_at
                + registration.native_policy.max_run_age_seconds
                and registration.native_policy.environment_updated_at
                <= registration.control_run.dispatched_at
            ):
                raise ApprovalBrokerDenied("broker_not_valid")
        return min(current.manifest.expires_at, policy.valid_until)

    @staticmethod
    def _row(db: sqlite3.Connection, request_id: str) -> tuple[sqlite3.Row, ApprovalBrokerSnapshot]:
        try:
            _uuid(request_id)
        except (ValueError, TypeError, AttributeError):
            raise ApprovalBrokerDenied("broker_invalid_inputs") from None
        row = db.execute("SELECT * FROM approval_runs WHERE request_id=?", (request_id,)).fetchone()
        if row is None:
            raise ApprovalBrokerDenied("broker_registration_unavailable")
        try:
            registration = ApprovalRunRegistration.from_json(row["registration"])
            if (
                registration.to_json() != row["registration"]
                or registration.digest != row["registration_digest"]
                or registration.request.digest != row["registry_digest"]
                or registration.request.manifest.request_id != row["request_id"]
                or (registration.control_run.repository_id, registration.control_run.run_id, 1)
                != (row["repository_id"], row["run_id"], row["run_attempt"])
            ):
                raise ValueError()
            observation = None
            if row["observation"] is not None:
                observation = JoinedApprovalObservation.from_json(row["observation"])
                _bound_observation(registration, observation)
                if (
                    observation.to_json() != row["observation"]
                    or observation.digest != row["observation_digest"]
                    or observation.oidc_evidence.token_digest != row["token_digest"]
                    or observation.oidc_evidence.token_id_digest != row["token_id_digest"]
                ):
                    raise ValueError()
            elif any(row[name] is not None for name in (
                "observation_digest", "token_digest", "token_id_digest",
            )):
                raise ValueError()
            receipt = None
            if row["receipt"] is not None:
                data = _load(row["receipt"], {item.name for item in fields(ExecutionReceipt)})
                receipt = ExecutionReceipt(**data)
                _uuid(receipt.request_id)
                _uuid(receipt.execution_id)
                _digest(receipt.manifest_digest, "manifest_digest")
                _timestamp(receipt.consumed_at, "consumed_at")
                if (
                    _canonical(asdict(receipt)) != row["receipt"]
                    or sha256_digest(row["receipt"].encode("utf-8")) != row["receipt_digest"]
                    or receipt.request_id != request_id
                    or receipt.manifest_digest != registration.request.manifest.digest
                    or observation is None
                    or not observation.observed_at <= receipt.consumed_at < observation.expires_at
                ):
                    raise ValueError()
            elif row["receipt_digest"] is not None:
                raise ValueError()
            state, reason = row["state"], row["reason"]
            if (
                state not in {"registered", "evaluating", "observed", "denied", "preparing", "prepared", "unknown"}
                or (reason is not None and reason not in _REASONS)
                or (state in {"registered", "evaluating", "observed", "preparing", "prepared"} and reason is not None)
                or (state in {"denied", "unknown"} and reason is None)
                or (state in {"registered", "evaluating", "denied"} and observation is not None)
                or (state in {"observed", "preparing", "prepared"} and observation is None)
                or (state == "prepared" and receipt is None)
                or (receipt is not None and state not in {"prepared", "unknown"})
            ):
                raise ValueError()
            return row, ApprovalBrokerSnapshot(registration, state, observation, reason, receipt)
        except (ValueError, TypeError, RecursionError, OverflowError, ApprovalBrokerDenied):
            raise ApprovalBrokerDenied("broker_record_corrupt") from None

    def register(self, registration: ApprovalRunRegistration) -> str:
        """Associate an existing proposed request with one first-attempt control run."""
        if type(registration) is not ApprovalRunRegistration:
            raise ApprovalBrokerDenied("broker_invalid_inputs")
        try:
            if ApprovalRunRegistration.from_json(registration.to_json()) != registration:
                raise ValueError()
        except (ValueError, TypeError, RecursionError, OverflowError):
            raise ApprovalBrokerDenied("broker_invalid_inputs") from None
        self._revalidate(registration.request, registration)
        with self._transaction() as db:
            self._revalidate(registration.request, registration)
            run = registration.control_run
            try:
                db.execute(
                    "INSERT INTO approval_runs "
                    "(request_id,registration,registration_digest,registry_digest,"
                    "repository_id,run_id,run_attempt,state) VALUES (?,?,?,?,?,?,1,'registered')",
                    (run.request_id, registration.to_json(), registration.digest,
                     registration.request.digest, run.repository_id, run.run_id),
                )
            except sqlite3.IntegrityError:
                raise ApprovalBrokerDenied("broker_registration_reused") from None
        return registration.digest

    def inspect(self, request_id: str) -> ApprovalBrokerSnapshot:
        """Decode all bound private state; interrupted intents never become resumable."""
        with self._transaction() as db:
            _, snapshot = self._row(db, request_id)
        if snapshot.state in {"evaluating", "preparing"}:
            return ApprovalBrokerSnapshot(
                snapshot.registration, "unknown", snapshot.observation, "broker_interrupted", None,
            )
        return snapshot

    def _terminal(self, request_id: str, expected: str, state: str, reason: str) -> None:
        with self._transaction() as db:
            row, _ = self._row(db, request_id)
            completed = {"evaluating": "observed", "preparing": "prepared"}.get(expected)
            if row["state"] == completed:
                # A completion commit may have succeeded before the caller saw
                # an exception. Retain metadata, but never adopt the completion.
                state, reason = "unknown", "broker_completion_unknown"
            elif row["state"] != expected:
                raise ApprovalBrokerDenied("broker_completion_unknown")
            db.execute(
                "UPDATE approval_runs SET state=?,reason=? WHERE request_id=?",
                (state, reason, request_id),
            )

    def observe(
        self, request_id: str, current: RegistryRequest, *,
        native_verifier: GitHubNativeApprovalVerifier, oidc_verifier: GitHubOidcVerifier,
        token: str,
    ) -> JoinedApprovalObservation:
        """One durable verification attempt; observations NEVER authorize or enqueue."""
        from .github_approval import GitHubNativeApprovalVerifier
        from .github_oidc import GitHubOidcVerifier, RegisteredOidcRequest

        if (
            not isinstance(native_verifier, GitHubNativeApprovalVerifier)
            or not isinstance(oidc_verifier, GitHubOidcVerifier)
            or type(token) is not str or len(token) > 32768
            or re.fullmatch(r"[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+", token) is None
        ):
            raise ApprovalBrokerDenied("broker_invalid_inputs")
        _analysis(current)
        if current.manifest.request_id != request_id:
            raise ApprovalBrokerDenied("broker_binding_mismatch")
        with self._transaction() as db:
            row, snapshot = self._row(db, request_id)
            if row["state"] != "registered":
                raise ApprovalBrokerDenied("broker_not_registered")
            registration = snapshot.registration
            self._revalidate(current, registration)
            db.execute("UPDATE approval_runs SET state='evaluating' WHERE request_id=?", (request_id,))
        # The intent has committed. Any later failure is terminal, including
        # callback crashes, cancellation and inability to persist completion.
        try:
            first, first_reads = _native_read(native_verifier, registration)
            oidc = oidc_verifier.verify(
                token, current.manifest,
                RegisteredOidcRequest(registration.control_run, registration.oidc_policy.digest),
                registration.native_policy, registration.oidc_policy,
            )
            second, second_reads = _native_read(native_verifier, registration)
            _evidence(first, oidc)
            _evidence(second, oidc)
            before, after = asdict(first), asdict(second)
            for name in ("observed_at", "expires_at"):
                before.pop(name)
                after.pop(name)
            if first_reads is not None and second_reads is not None:
                if not first_reads or first_reads != second_reads:
                    raise ApprovalBrokerDenied("broker_evidence_changed")
                # Existing native hash includes observation times. Actual API
                # content drift is checked by the complete ordered GET digests.
                before.pop("evidence_digest")
                after.pop("evidence_digest")
            if before != after or second.observed_at < first.observed_at:
                raise ApprovalBrokerDenied("broker_evidence_changed")
            policy_expiry = self._revalidate(current, registration)
            now = self._now()
            expiry = min(
                first.expires_at, second.expires_at, oidc.expires_at, policy_expiry,
                registration.control_run.dispatched_at + registration.native_policy.max_run_age_seconds,
                oidc.issued_at + registration.oidc_policy.max_token_age_seconds,
            )
            observation = JoinedApprovalObservation(
                current.digest, registration.digest, first, oidc, now, expiry,
            )
            _bound_observation(registration, observation)
            _bound_observation(registration, JoinedApprovalObservation(
                current.digest, registration.digest, second, oidc, now, expiry,
            ))
            if (
                second.observed_at > now
                or oidc.token_digest != sha256_digest(token.encode("utf-8"))
            ):
                raise ApprovalBrokerDenied("broker_evidence_invalid")
            with self._transaction() as db:
                row, _ = self._row(db, request_id)
                if row["state"] != "evaluating":
                    raise ApprovalBrokerDenied("broker_completion_unknown")
                self._revalidate(current, registration)
                if not observation.observed_at <= self._now() < observation.expires_at:
                    raise ApprovalBrokerDenied("broker_not_valid")
                try:
                    db.execute(
                        "UPDATE approval_runs SET state='observed',observation=?,"
                        "observation_digest=?,token_digest=?,token_id_digest=? WHERE request_id=?",
                        (observation.to_json(), observation.digest, oidc.token_digest,
                         oidc.token_id_digest, request_id),
                    )
                except sqlite3.IntegrityError:
                    raise ApprovalBrokerDenied("broker_token_replayed") from None
            return observation
        except BaseException as error:
            reason = (
                error.reason if isinstance(error, ApprovalBrokerDenied)
                else "broker_verification_denied" if isinstance(error, AuthorizationDenied)
                else "broker_evidence_invalid" if isinstance(error, (ValueError, TypeError, RecursionError, OverflowError))
                else "broker_completion_unknown"
            )
            state = "unknown" if reason == "broker_completion_unknown" else "denied"
            try:
                self._terminal(request_id, "evaluating", state, reason)
            except (ApprovalBrokerDenied, RegistryDenied, sqlite3.Error):
                raise ApprovalBrokerDenied("broker_completion_unknown") from None
            if not isinstance(error, Exception):
                raise
            raise ApprovalBrokerDenied(reason) from None
