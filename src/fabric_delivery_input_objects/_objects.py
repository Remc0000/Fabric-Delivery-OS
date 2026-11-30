"""Guarded private UTF-8 objects; no authenticated upload, signer or grant."""

from __future__ import annotations

from dataclasses import asdict, dataclass, fields
import os
from pathlib import Path
import time
from typing import Callable, Self
from uuid import uuid4

from fabric_delivery_authority._schemas import DIGEST, TIME, UUID, validate
from fabric_delivery_authority_state import _state as base
from fabric_delivery_core.agent_host import AgentHostDenied, _json, _path


class InputObjectDenied(ValueError):
    """Closed refusal, without private bytes, identifiers or paths."""


def _require(condition: bool, reason: str) -> None:
    if not condition:
        raise InputObjectDenied(reason)


def _state_error(error: base.AuthorityStateDenied) -> InputObjectDenied:
    reasons = {
        "state_replayed": "input_object_attempt_burned",
        "state_expired": "input_object_expired",
        "state_capacity": "input_object_capacity",
        "state_quarantined": "input_object_quarantined",
        "state_path_denied": "input_object_path_denied",
        "state_binding_denied": "input_object_binding_changed",
    }
    return InputObjectDenied(reasons.get(error.reason, "input_object_storage_uncertain"))


def _bytes(raw: bytes) -> None:
    _require(type(raw) is bytes and 1 <= len(raw) <= 65536 and not raw.startswith(b"\xef\xbb\xbf"),
             "input_object_bytes_denied")
    try:
        raw.decode("utf-8", errors="strict")
    except UnicodeError:
        raise InputObjectDenied("input_object_bytes_denied") from None


@dataclass(frozen=True)
class FrozenInputReference:
    """Private expected binding; constructing it authenticates nothing."""

    storage_object_id: str
    request_id: str
    input_digest: str
    input_byte_count: int
    created_at: int
    expires_at: int
    schema_version: int = 1

    def __post_init__(self) -> None:
        try:
            for value in (self.storage_object_id, self.request_id):
                validate(value, UUID)
            validate(self.input_digest, DIGEST)
            for value in (self.created_at, self.expires_at):
                validate(value, TIME)
            _require(type(self.schema_version) is int and self.schema_version == 1
                     and type(self.input_byte_count) is int and 1 <= self.input_byte_count <= 65536
                     and self.created_at < self.expires_at <= self.created_at + 3600,
                     "input_object_reference_denied")
        except (ValueError, TypeError):
            raise InputObjectDenied("input_object_reference_denied") from None

    @property
    def execution_enabled(self) -> bool:
        return False

    @property
    def digest(self) -> str:
        return base._hash(asdict(self))

    def to_json(self) -> str:
        return base._canonical({
            **asdict(self), "reference_digest": self.digest, "execution_enabled": False,
            "unknown": ["authenticated_scope_and_seal", "host_ACLs_and_clock",
                        "directory_power_loss_durability", "live_authority"],
        }).decode()


class _InputState(base.AuthorityStateStore):
    _app = 0x46444950
    _version = 1
    _guard_prefix = "FDOINPUT1:"
    _sql = {
        "meta": base._SQL["meta"],
        "objects": """CREATE TABLE objects (
            request_id TEXT PRIMARY KEY, object_id TEXT NOT NULL UNIQUE,
            record BLOB NOT NULL CHECK(length(record) BETWEEN 1 AND 8192),
            input BLOB NOT NULL CHECK(length(input) BETWEEN 1 AND 65536)
        )""",
    }


class PrivateInputObjectStore:
    """Input-only composition; no authority-state operations or model interface."""

    def __init__(
        self, directory: str | Path, expected_store_id: str, expected_file_identities: tuple,
        expected_snapshot_digest: str,
        *, clock: Callable[[], int] | None = None,
    ) -> None:
        self._clock_setup(clock)
        try:
            validate(expected_snapshot_digest, DIGEST)
        except (ValueError, TypeError):
            raise InputObjectDenied("input_object_reference_denied") from None
        path = self._database(directory)
        try:
            self._state = _InputState.open(path, expected_store_id, expected_file_identities)
            self._expected_snapshot = expected_snapshot_digest
            with self._state._transaction() as (db, _):
                self._check_snapshot(db)
        except base.AuthorityStateDenied as error:
            raise _state_error(error) from None

    @staticmethod
    def _database(directory: str | Path) -> Path:
        try:
            root, _ = _path(directory, directory=True)
            _require(os.name == "nt" and root.drive.upper() == "D:", "input_object_path_denied")
            import ctypes
            _require(ctypes.windll.kernel32.GetDriveTypeW(root.anchor) == 3, "input_object_path_denied")
            return root / "input-objects.sqlite"
        except AgentHostDenied:
            raise InputObjectDenied("input_object_path_denied") from None

    def _clock_setup(self, clock: Callable[[], int] | None) -> None:
        _require(clock is None or callable(clock), "input_object_config_denied")
        self._clock = clock if clock is not None else (lambda: time.time_ns() // 1_000_000_000)
        self._last_now = None

    @classmethod
    def create(cls, directory: str | Path, *, clock: Callable[[], int] | None = None) -> Self:
        """Create only a new guarded input store; retain its exact private IDs."""
        instance = cls.__new__(cls)
        instance._clock_setup(clock)
        path = cls._database(directory)
        try:
            instance._state = _InputState.create(path)
            instance._expected_snapshot = base._hash({
                "store_id": instance._state.store_id, "last_time": 0, "objects": [],
            })
        except base.AuthorityStateDenied as error:
            raise _state_error(error) from None
        return instance

    @property
    def store_id(self) -> str:
        return self._state.store_id

    @property
    def file_identities(self) -> tuple:
        return self._state.file_identities

    @property
    def snapshot_digest(self) -> str:
        """Last successfully returned state; never derived for unknown outcomes."""
        return self._expected_snapshot

    def _snapshot(self, db) -> str:
        rows = db.execute(
            """SELECT
            CASE WHEN typeof(request_id)='text' AND length(request_id)=36 THEN request_id ELSE NULL END,
            CASE WHEN typeof(object_id)='text' AND length(object_id)=36 THEN object_id ELSE NULL END,
            CASE WHEN typeof(record)='blob' AND length(record) BETWEEN 1 AND 8192 THEN record ELSE NULL END
            FROM objects ORDER BY request_id LIMIT 513"""
        ).fetchall()
        base._check(len(rows) <= 512, "state_capacity")
        records = []
        for request_id, object_id, record in rows:
            base._check(type(request_id) is str and type(object_id) is str and type(record) is bytes,
                        "state_binding_denied")
            records.append([request_id, object_id, base._raw_hash(record)])
        return base._hash({
            "store_id": self.store_id,
            "last_time": db.execute("SELECT last_time FROM meta").fetchone()[0],
            "objects": records,
        })

    def _check_snapshot(self, db) -> None:
        base._check(self._snapshot(db) == self._expected_snapshot, "state_binding_denied")

    def _time(self) -> int:
        try:
            now = self._clock()
            validate(now, TIME)
        except Exception:
            raise base.AuthorityStateDenied("state_expired") from None
        base._check(self._last_now is None or now >= self._last_now, "state_expired")
        self._last_now = now
        return now

    def _now(self, db) -> int:
        now = self._time()
        base._check(now >= db.execute("SELECT last_time FROM meta").fetchone()[0], "state_expired")
        return now

    def freeze(self, request_id: str, raw: bytes, *, expected_digest: str, expires_at: int) -> FrozenInputReference:
        """Atomically freeze supplied bytes; no human or seal authentication."""
        _bytes(raw)
        try:
            validate(request_id, UUID)
            validate(expected_digest, DIGEST)
            validate(expires_at, TIME)
        except (ValueError, TypeError):
            raise InputObjectDenied("input_object_reference_denied") from None
        _require(base._raw_hash(raw) == expected_digest, "input_object_binding_changed")
        try:
            with self._state._transaction() as (db, marker):
                now = self._now(db)
                base._check(now < expires_at <= now + 3600, "state_expired")
                base._check(db.execute("SELECT 1 FROM objects WHERE request_id=?", (request_id,)).fetchone() is None,
                            "state_replayed")
                self._check_snapshot(db)
                base._check(db.execute("SELECT count(*) FROM objects").fetchone()[0] < 512, "state_capacity")
                reference = FrozenInputReference(str(uuid4()), request_id, expected_digest, len(raw), now, expires_at)
                observed = self._now(db)
                base._check(observed < expires_at, "state_expired")
                self._state._arm(marker)
                db.execute("INSERT INTO objects VALUES (?,?,?,?)", (
                    request_id, reference.storage_object_id, base._canonical(asdict(reference)), raw,
                ))
                db.execute("UPDATE meta SET last_time=?", (observed,))
                snapshot = self._snapshot(db)
            base._check(self._time() < expires_at, "state_expired")
            self._expected_snapshot = snapshot
            return reference
        except base.AuthorityStateDenied as error:
            raise _state_error(error) from None

    def _load(self, request_id: str, expected: FrozenInputReference | None) -> tuple[FrozenInputReference, bytes]:
        try:
            validate(request_id, UUID)
        except (ValueError, TypeError):
            raise InputObjectDenied("input_object_reference_denied") from None
        try:
            with self._state._transaction() as (db, _):
                now = self._now(db)
                self._check_snapshot(db)
                row = db.execute(
                    """SELECT object_id,
                    CASE WHEN typeof(record)='blob' AND length(record)<=8192 THEN record ELSE NULL END,
                    CASE WHEN typeof(input)='blob' AND length(input)<=65536 THEN input ELSE NULL END
                    FROM objects WHERE request_id=?""", (request_id,),
                ).fetchone()
                base._check(row is not None and type(row[1]) is bytes and type(row[2]) is bytes, "state_binding_denied")
                try:
                    record = _json(row[1].decode("utf-8", errors="strict"))
                    _require(set(record) == {item.name for item in fields(FrozenInputReference)}
                             and base._canonical(record) == row[1], "input_object_storage_uncertain")
                    reference = FrozenInputReference(**record)
                    _bytes(row[2])
                except (ValueError, TypeError, UnicodeError, RecursionError):
                    base._check(False, "state_binding_denied")
                base._check(reference.request_id == request_id and reference.storage_object_id == row[0]
                            and len(row[2]) == reference.input_byte_count
                            and base._raw_hash(row[2]) == reference.input_digest, "state_binding_denied")
                base._check(expected is None or reference == expected, "state_binding_denied")
                base._check(reference.created_at <= now < reference.expires_at, "state_expired")
                base._check(self._now(db) < reference.expires_at, "state_expired")
                raw = row[2]
            base._check(self._time() < reference.expires_at, "state_expired")
            return reference, raw
        except base.AuthorityStateDenied as error:
            raise _state_error(error) from None

    def inspect(self, request_id: str) -> FrozenInputReference:
        """Inspect inert private metadata, never accepted scope or authority."""
        return self._load(request_id, None)[0]

    def read(self, expected: FrozenInputReference) -> bytes:
        """Read under quarantine checks against the protected original reference."""
        _require(type(expected) is FrozenInputReference, "input_object_reference_denied")
        try:
            checked = FrozenInputReference(**asdict(expected))
        except (ValueError, TypeError):
            raise InputObjectDenied("input_object_reference_denied") from None
        return self._load(checked.request_id, checked)[1]
