"""Single-database consumption with a conservative ordinary-file fault guard."""

from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass, fields, replace
import hashlib
import json
import os
from pathlib import Path
import secrets
import sqlite3
import stat
import time
from typing import TYPE_CHECKING, NoReturn, Self
from uuid import UUID, uuid4

if TYPE_CHECKING:
    from fabric_delivery_authority import AuthorityContext, AuthorityVerificationBundle, ScopeVerificationBundle


_APP = 0x46444153
_SQL = {
    "meta": """CREATE TABLE meta (
        singleton INTEGER PRIMARY KEY CHECK(singleton=1),
        store_id TEXT NOT NULL, last_time INTEGER NOT NULL CHECK(last_time>=0)
    )""",
    "counters": """CREATE TABLE counters (
        credential_hash TEXT PRIMARY KEY, key_hash TEXT NOT NULL UNIQUE,
        enrollment_hash TEXT NOT NULL, epoch INTEGER NOT NULL CHECK(epoch>0),
        sign_count INTEGER NOT NULL CHECK(sign_count BETWEEN 0 AND 4294967295)
    )""",
    "challenges": """CREATE TABLE challenges (
        challenge_id TEXT PRIMARY KEY, logical_hash TEXT NOT NULL UNIQUE,
        binding_hash TEXT NOT NULL UNIQUE, payload_hash TEXT NOT NULL,
        context_hash TEXT NOT NULL, credential_hash TEXT NOT NULL,
        record BLOB NOT NULL, prepared_at INTEGER NOT NULL, expires_at INTEGER NOT NULL,
        state TEXT NOT NULL CHECK(state IN ('pending','denied','consumed')),
        reason TEXT, FOREIGN KEY(credential_hash) REFERENCES counters(credential_hash)
    )""",
    "consumptions": """CREATE TABLE consumptions (
        challenge_id TEXT PRIMARY KEY, package_hash TEXT NOT NULL UNIQUE,
        assertion_hash TEXT NOT NULL, context_hash TEXT NOT NULL,
        authority_hash TEXT NOT NULL, decision TEXT NOT NULL CHECK(decision IN ('approve','reject')),
        consumed_at INTEGER NOT NULL, sign_count INTEGER NOT NULL,
        FOREIGN KEY(challenge_id) REFERENCES challenges(challenge_id)
    )""",
    "terminal_ids": """CREATE TABLE terminal_ids (
        identity TEXT PRIMARY KEY, challenge_id TEXT NOT NULL,
        FOREIGN KEY(challenge_id) REFERENCES consumptions(challenge_id)
    )""",
}
_REASONS = frozenset({
    "state_invalid", "state_path_denied", "state_file_replaced", "state_schema_denied",
    "state_quarantined", "state_outcome_unknown", "state_replayed", "state_binding_denied",
    "state_expired", "state_counter_denied", "state_crypto_denied", "state_capacity",
    "state_scope_join_unsupported",
})


class AuthorityStateDenied(ValueError):
    """Sanitized closed denial; unknown storage outcomes never imply a refund."""

    def __init__(self, reason: str):
        self.reason = reason if reason in _REASONS else "state_invalid"
        super().__init__(self.reason)


def _check(condition: bool, reason: str = "state_invalid") -> None:
    if not condition:
        raise AuthorityStateDenied(reason)


def _now() -> int:
    return int(time.time())


def _canonical(value: object) -> bytes:
    return json.dumps(value, sort_keys=True, ensure_ascii=True, separators=(",", ":"), allow_nan=False).encode()


def _hash(value: object) -> str:
    return _raw_hash(_canonical(value))


def _raw_hash(value: bytes) -> str:
    return "sha256:" + hashlib.sha256(value).hexdigest()


def _uuid(value: str) -> None:
    _check(type(value) is str and str(UUID(value, version=4)) == value)
    _check(UUID(value).version == 4)


def _identity(path: Path, *, directory: bool = False) -> tuple[int, int]:
    entry = path.lstat()
    _check(not stat.S_ISLNK(entry.st_mode), "state_path_denied")
    _check(not getattr(entry, "st_file_attributes", 0) & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 1024), "state_path_denied")
    _check(stat.S_ISDIR(entry.st_mode) if directory else stat.S_ISREG(entry.st_mode), "state_path_denied")
    if not directory:
        _check(entry.st_nlink == 1, "state_path_denied")
    return entry.st_dev, entry.st_ino


def _path(path: Path) -> Path:
    _check(isinstance(path, Path) and path.is_absolute(), "state_path_denied")
    _check(not any(p in (".", "..") for p in path.parts), "state_path_denied")
    _check(":" not in path.name and "?" not in str(path), "state_path_denied")
    if os.name == "nt":
        _check(path.drive.upper() == "D:", "state_path_denied")
        import ctypes
        _check(ctypes.windll.kernel32.GetDriveTypeW(path.anchor) == 3, "state_path_denied")
    for parent in reversed(path.parents):
        _identity(parent, directory=True)
    return path


def _connect(path: Path) -> sqlite3.Connection:
    return sqlite3.connect(path.as_uri() + "?mode=rw", uri=True, timeout=10, isolation_level=None)


def _unit():
    # Optional crypto is loaded ONLY by explicit cryptographic state operations.
    from fabric_delivery_authority import AuthorityContext, AuthorityDenied, verify_authority, verify_scope
    from fabric_delivery_authority._records import _b64, _bytes, _data, _hash as authority_hash, _json
    return AuthorityContext, AuthorityDenied, verify_authority, verify_scope, _b64, _bytes, _data, authority_hash, _json


def _signed_record(token: str, kind: str) -> dict:
    # Extraction is not verification; callers ALWAYS invoke unit1 independently.
    _, _, _, _, _, decode, data, _, strict_json = _unit()
    _check(type(token) is str and len(token) <= 262144)
    segments = token.split(".")
    _check(len(segments) == 3)
    envelope = strict_json(decode(segments[1], 196608))
    return data(kind, _canonical(envelope["record"]))


def _context_hash(context, *, fixed: bool) -> str:
    result = {}
    mutable = {"now", "snapshot_created_at", "snapshot_expires_at", "current_sign_count", "used_ids", "execution_challenge"}
    for field in fields(context):
        if fixed and field.name in mutable:
            continue
        value = getattr(context, field.name)
        if field.name == "keys":
            value = sorted([
                {"purpose": k.purpose, "key_version": k.key_version, "issuer": k.issuer,
                 "audience": k.audience, "spki": _raw_hash(k.spki)} for k in value
            ], key=lambda k: k["purpose"])
        elif type(value) is bytes:
            value = _raw_hash(value)
        elif type(value) is frozenset:
            value = sorted(value)
        result[field.name] = value
    return _hash(result)


def _credential(enrollment: dict) -> tuple[str, str, str, int]:
    _, _, _, _, _, decode, _, authority_hash, _ = _unit()
    return (
        _hash([enrollment["rp_id"], enrollment["credential_id"]]),
        _raw_hash(decode(enrollment["credential_public_key_cose"], 77)),
        authority_hash(enrollment), enrollment["epoch"],
    )


def _package_hash(bundle) -> str:
    return _hash({
        "policy": _raw_hash(bundle.scope.policy_jws.encode()),
        "enrollment": _raw_hash(bundle.scope.enrollment_jws.encode()),
        "seal": _raw_hash(bundle.scope.input_seal_jws.encode()),
        "scope": _raw_hash(bundle.scope.scope_evidence),
        "input": _raw_hash(bundle.scope.input_bytes),
        "authority": _raw_hash(bundle.authority_jws.encode()),
        "assurance": _raw_hash(bundle.assurance_jws.encode()),
        "observer": _raw_hash(bundle.observer_jws.encode()),
    })


@dataclass(frozen=True)
class PreparedChallenge:
    """Committed private challenge bytes; neither source authentication nor grant."""

    challenge_id: str
    challenge: bytes
    binding_digest: str


@dataclass(frozen=True)
class StateOutcome:
    """Private digest-only local state observation, never execution permission."""

    challenge_id: str
    state: str
    reason: str | None
    binding_digest: str
    package_digest: str | None = None
    sign_count: int | None = None
    decision: str | None = None

    @property
    def execution_enabled(self) -> bool:
        return False


@dataclass(frozen=True)
class ConsumptionReceipt(StateOutcome):
    """Known committed local consumption; external authentication remains unproven."""

    @property
    def requires_external_reverification(self) -> bool:
        return True


class AuthorityStateStore:
    """Privileged local state API; no authenticated ingress or recovery API.

    Protect both files and their directory using independently reviewed hosting.
    A matching store ID, typed context or digest is NOT authenticated authority.
    """

    _sql = _SQL
    _app = _APP
    _version = 1
    _guard_prefix = "FDOAUTHSTATE1:"

    def __init__(self, path: Path, store_id: str):
        self.path = _path(path)
        _uuid(store_id)
        self.store_id = store_id
        self.guard = path.with_name(path.name + ".guard")
        self._ids = (_identity(path), _identity(self.guard))
        self._halted = False

    @classmethod
    def create(cls, path: Path) -> Self:
        """Exclusively initialize new ordinary local files, never adopt existing ones.

        Parameters
        ----------
        path : Path
            Absolute private database path in an existing ordinary local directory.

        Returns
        -------
        AuthorityStateStore
            Initialized store with its out-of-band UUID; not root enrollment.
        """
        try:
            path = _path(path)
            guard = path.with_name(path.name + ".guard")
            _check(not path.exists() and not guard.exists(), "state_path_denied")
            store_id = str(uuid4())
            for target, data in ((guard, cls._guard_bytes(store_id, True)), (path, b"")):
                fd = os.open(target, os.O_CREAT | os.O_EXCL | os.O_WRONLY | getattr(os, "O_BINARY", 0), 0o600)
                try:
                    if data:
                        _check(os.write(fd, data) == len(data), "state_outcome_unknown")
                    os.fsync(fd)
                finally:
                    os.close(fd)
            store = cls(path, store_id)
            with store._transaction(initializing=True) as (db, _):
                for sql in cls._sql.values():
                    db.execute(sql)
                db.execute("INSERT INTO meta VALUES (1, ?, 0)", (store_id,))
                db.execute(f"PRAGMA application_id={cls._app}")
                db.execute(f"PRAGMA user_version={cls._version}")
            return store
        except AuthorityStateDenied:
            raise
        except Exception:
            raise AuthorityStateDenied("state_path_denied") from None

    @classmethod
    def open(cls, path: Path, expected_store_id: str, expected_file_identities: tuple) -> Self:
        """Open only exact existing state/guard identity and schema.

        Parameters
        ----------
        path : Path
            Existing ordinary local database; no creation or migration.
        expected_store_id : str
            Independently configured exact store UUID, not caller authority.
        expected_file_identities : tuple
            Exact independently retained database/guard (device,inode) pairs.
        """
        try:
            store = cls(path, expected_store_id)
            _check(type(expected_file_identities) is tuple and store._ids == expected_file_identities, "state_file_replaced")
            with store._transaction():
                pass
            return store
        except AuthorityStateDenied:
            raise
        except Exception:
            raise AuthorityStateDenied("state_path_denied") from None

    @property
    def file_identities(self) -> tuple:
        """Observed file identities to retain privately; not authenticated pins."""
        return self._ids

    @classmethod
    def _guard_bytes(cls, store_id: str, armed: bool) -> bytes:
        return (cls._guard_prefix + store_id + ":" + ("1" if armed else "0") + "\n").encode("ascii")

    def _identities(self) -> None:
        _path(self.path)
        _check((_identity(self.path), _identity(self.guard)) == self._ids, "state_file_replaced")

    def _guard_read(self, *, initializing: bool = False) -> None:
        self._identities()
        _check(not self._halted, "state_quarantined")
        raw = self.guard.read_bytes()
        _check(raw == self._guard_bytes(self.store_id, initializing), "state_quarantined")

    def _guard_write(self, armed: bool) -> None:
        self._identities()
        fd = os.open(self.guard, os.O_RDWR | getattr(os, "O_BINARY", 0))
        try:
            _check((os.fstat(fd).st_dev, os.fstat(fd).st_ino) == self._ids[1], "state_file_replaced")
            raw = self._guard_bytes(self.store_id, armed)
            _check(os.fstat(fd).st_size == len(raw), "state_quarantined")
            _check(os.write(fd, raw) == len(raw), "state_outcome_unknown")
            os.fsync(fd)
        finally:
            os.close(fd)

    def _schema(self, db, *, initializing: bool = False) -> None:
        _check(db.execute("PRAGMA journal_mode").fetchone()[0] == "delete", "state_schema_denied")
        actual = dict(db.execute("SELECT name,sql FROM sqlite_master WHERE name NOT LIKE 'sqlite\\_%' ESCAPE '\\'"))
        _check(actual == ({} if initializing else self._sql), "state_schema_denied")
        _check(db.execute("PRAGMA application_id").fetchone()[0] == (0 if initializing else self._app), "state_schema_denied")
        _check(db.execute("PRAGMA user_version").fetchone()[0] == (0 if initializing else self._version), "state_schema_denied")
        if not initializing:
            rows = db.execute("SELECT singleton,store_id,last_time FROM meta").fetchall()
            _check(len(rows) == 1 and rows[0][0:2] == (1, self.store_id), "state_schema_denied")
            _check(type(rows[0][2]) is int and rows[0][2] >= 0, "state_schema_denied")

    @contextmanager
    def _transaction(self, *, initializing: bool = False):
        db = None
        armed = initializing
        try:
            self._guard_read(initializing=initializing)
            db = _connect(self.path)
            db.execute("PRAGMA foreign_keys=ON")
            db.execute("PRAGMA synchronous=FULL")
            db.execute("BEGIN IMMEDIATE")
            self._guard_read(initializing=initializing)
            self._schema(db, initializing=initializing)
            # Nested helper marks this connection's write attempts explicitly.
            marker = [armed]
            yield db, marker
            armed = marker[0]
            self._identities()
            self._schema(db)
            db.commit()
            self._identities()
            if armed:
                self._guard_write(False)
        except BaseException as exc:
            if "marker" in locals():
                armed = marker[0]
            if armed:
                self._halted = True
            if db is not None:
                try:
                    db.rollback()
                except BaseException:
                    self._halted = True
                    armed = True
            if armed:
                raise AuthorityStateDenied("state_outcome_unknown") from None
            if isinstance(exc, AuthorityStateDenied):
                raise
            raise AuthorityStateDenied("state_outcome_unknown") from None
        finally:
            if db is not None:
                db.close()

    def _arm(self, marker: list) -> None:
        marker[0] = True
        self._guard_write(True)

    @staticmethod
    def _clock(db, context) -> int:
        now = _now()
        _check(type(context.now) is int and context.now == now, "state_expired")
        _check(now >= db.execute("SELECT last_time FROM meta").fetchone()[0], "state_expired")
        return now

    def _scope_predecessor(self, db, scope, context) -> None:
        """Schema 1 accepts its historical scope without a local scope ledger."""

    def prepare_execution(
        self, scope: ScopeVerificationBundle, consent: bytes,
        context: AuthorityContext, expires_at: int,
    ) -> PreparedChallenge:
        """Persist a fresh exact execution challenge after actual scope verification.

        Parameters
        ----------
        scope : ScopeVerificationBundle
            Original signed historical scope/input chain, not verification evidence.
        consent : bytes
            Exact unit1 consent grammar; immutable canonical payload binding.
        context : AuthorityContext
            Proposed current snapshot. Source authentication remains external.
        expires_at : int
            Exclusive deadline within signed policy and consent limits.

        Returns
        -------
        PreparedChallenge
            Bytes returned only after known durable local preparation.
        """
        try:
            Context, _, _, verify_scope, b64, _, data, ahash, _ = _unit()
            _check(type(context) is Context and type(consent) is bytes)
            payload = data("consent", consent)
            with self._transaction() as (db, marker):
                now = self._clock(db, context)
                proposed = data("challenge", context.execution_challenge)
                _check(type(expires_at) is int and now < expires_at <= min(now + 120, payload["expires_at"]), "state_expired")
                nonce = secrets.token_bytes(32)
                challenge = {
                    "schema_version": 1, "challenge_id": str(uuid4()), "domain": "FDO/consent/v1",
                    "nonce": b64(nonce),
                    "challenge_bytes": b64(hashlib.sha256(b"FDO/consent/v1\0" + nonce + b"\0" + _canonical(payload)).digest()),
                    "payload_digest": ahash(payload), "session_digest": proposed["session_digest"],
                    "enrollment_digest": context.current_enrollment_digest,
                    "created_at": now, "expires_at": expires_at, "state": "created",
                }
                effective = replace(context, execution_challenge=_canonical(challenge))
                proof = verify_scope(scope, effective)
                enrollment = _signed_record(scope.enrollment_jws, "enrollment")
                policy = _signed_record(scope.policy_jws, "policy")
                sealed_scope = data("scope_evidence", scope.scope_evidence)
                run = data("run_link", context.run_link)
                request = data("registry_request", context.registry_request)
                expected = {
                    "request_id": request["manifest"]["request_id"], "registry_digest": ahash(request),
                    "manifest_digest": ahash(request["manifest"]), "run_link": run, "run_link_digest": ahash(run),
                    "input_seal_digest": ahash(_signed_record(scope.input_seal_jws, "input_seal")),
                    "scope_evidence_digest": ahash(sealed_scope), "enrollment_digest": ahash(enrollment),
                    "enrollment_epoch": enrollment["epoch"], "github_reviewer_id": context.native_reviewer_id,
                    "authority_policy_digest": ahash(policy), "admission_policy_digest": policy["admission_policy_digest"],
                    "separation_policy_digest": policy["separation_policy_digest"],
                    "joined_observation_digest": context.joined_observation_digest,
                    "acceptance_refs": policy["acceptance_refs"], "budget": policy["budget"],
                    "issuer_id": policy["issuer_id"], "audience": policy["importer_audience"],
                }
                _check(all(payload[k] == v for k, v in expected.items()), "state_binding_denied")
                _check(expires_at <= min(now + policy["challenge_lifetime_seconds"], policy["expires_at"], enrollment["expires_at"]), "state_expired")
                credential, key, enrolled, epoch = _credential(enrollment)
                counter = db.execute("SELECT key_hash,enrollment_hash,epoch,sign_count FROM counters WHERE credential_hash=?", (credential,)).fetchone()
                if counter is None:
                    _check(db.execute("SELECT 1 FROM counters WHERE key_hash=?", (key,)).fetchone() is None, "state_counter_denied")
                    _check(context.prior_scope_sign_count == enrollment["initial_sign_count"], "state_counter_denied")
                    _check(proof.new_sign_count == context.current_sign_count, "state_counter_denied")
                else:
                    _check(counter == (key, enrolled, epoch, context.current_sign_count), "state_counter_denied")
                self._scope_predecessor(db, scope, context)
                logical = ahash(["FDO/consent/v1", run["request_id"], run["repository_id"], run["run_id"], run["run_attempt"], run["gate_environment"]])
                fixed = _context_hash(context, fixed=True)
                binding = ahash([logical, ahash(payload), fixed, proposed["session_digest"], credential, key, enrolled, epoch])
                _check(db.execute("SELECT 1 FROM challenges WHERE logical_hash=? OR binding_hash=?", (logical, binding)).fetchone() is None, "state_replayed")
                _check(db.execute("SELECT count(*) FROM challenges").fetchone()[0] < 512, "state_capacity")
                self._clock(db, context)
                self._arm(marker)
                if counter is None:
                    db.execute("INSERT INTO counters VALUES (?,?,?,?,?)", (credential, key, enrolled, epoch, proof.new_sign_count))
                db.execute("INSERT INTO challenges VALUES (?,?,?,?,?,?,?,?,?,'pending',NULL)", (
                    challenge["challenge_id"], logical, binding, ahash(payload), fixed,
                    credential, _canonical(challenge), now, expires_at,
                ))
                db.execute("UPDATE meta SET last_time=?", (now,))
            return PreparedChallenge(challenge["challenge_id"], _canonical(challenge), binding)
        except AuthorityStateDenied:
            raise
        except Exception:
            raise AuthorityStateDenied("state_crypto_denied") from None

    def consume_execution(
        self, challenge_id: str, bundle: AuthorityVerificationBundle,
        context: AuthorityContext,
    ) -> ConsumptionReceipt:
        """Reverify exact raw chain and permanently consume inside the DB transaction.

        Parameters
        ----------
        challenge_id : str
            Exact known locally prepared challenge UUID.
        bundle : AuthorityVerificationBundle
            Original signatures, scope evidence and exact private input bytes.
        context : AuthorityContext
            Fresh proposed context with exact stored challenge and current count.

        Returns
        -------
        ConsumptionReceipt
            Known committed local outcome only, never importer authorization.

        Raises
        ------
        AuthorityStateDenied
            Closed permanent denial or conservative unknown/quarantine outcome.
        """
        denial = None
        try:
            _uuid(challenge_id)
            Context, CryptoDenied, verify_authority, _, _, _, data, ahash, _ = _unit()
            with self._transaction() as (db, marker):
                row = db.execute("SELECT binding_hash,payload_hash,context_hash,credential_hash,record,expires_at,state FROM challenges WHERE challenge_id=?", (challenge_id,)).fetchone()
                _check(row is not None, "state_binding_denied")
                _check(row[6] == "pending", "state_replayed")
                self._arm(marker)
                try:
                    from fabric_delivery_authority import AuthorityVerificationBundle
                    _check(type(bundle) is AuthorityVerificationBundle, "state_binding_denied")
                    _check(type(context) is Context, "state_binding_denied")
                    now = self._clock(db, context)
                    _check(now + context.clock_uncertainty_seconds < row[5], "state_expired")
                    _check(context.execution_challenge == row[4], "state_binding_denied")
                    _check(_context_hash(context, fixed=True) == row[2], "state_binding_denied")
                    authority = _signed_record(bundle.authority_jws, "authority")
                    _check(ahash(authority["consent"]) == row[1], "state_binding_denied")
                    enrollment = _signed_record(bundle.scope.enrollment_jws, "enrollment")
                    credential, key, enrolled, epoch = _credential(enrollment)
                    _check(credential == row[3], "state_binding_denied")
                    counter = db.execute("SELECT key_hash,enrollment_hash,epoch,sign_count FROM counters WHERE credential_hash=?", (credential,)).fetchone()
                    _check(counter == (key, enrolled, epoch, context.current_sign_count), "state_counter_denied")
                    self._scope_predecessor(db, bundle.scope, context)
                    terminal = frozenset(r[0] for r in db.execute("SELECT identity FROM terminal_ids"))
                    _check(type(context.used_ids) is frozenset and len(terminal | context.used_ids) <= 4096, "state_capacity")
                    effective = replace(context, used_ids=terminal | context.used_ids)
                    proof = verify_authority(bundle, effective)
                    self._clock(db, context)
                    _check(type(proof.new_sign_count) is int and proof.new_sign_count > counter[3], "state_counter_denied")
                except (AuthorityStateDenied, CryptoDenied) as exc:
                    denial = exc.reason if isinstance(exc, AuthorityStateDenied) else "state_crypto_denied"
                except (ValueError, TypeError, KeyError, AttributeError):
                    denial = "state_crypto_denied"
                if denial is not None:
                    db.execute("UPDATE challenges SET state='denied',reason=? WHERE challenge_id=?", (denial, challenge_id))
                    db.execute("UPDATE meta SET last_time=max(last_time,?)", (_now(),))
                else:
                    run = authority["consent"]["run_link"]
                    replay = {
                        authority["authority_id"], authority["consent"]["decision_id"], run["request_id"],
                        challenge_id, context.token_digest, context.token_id_digest,
                        ahash([run["repository_id"], run["run_id"], 1, run["gate_environment"]]),
                    }
                    package = _package_hash(bundle)
                    db.execute("INSERT INTO consumptions VALUES (?,?,?,?,?,?,?,?)", (
                        challenge_id, package, ahash(authority["assertion"]), _context_hash(effective, fixed=False),
                        ahash(authority), proof.decision, now, proof.new_sign_count,
                    ))
                    for identity in sorted(replay):
                        db.execute("INSERT INTO terminal_ids VALUES (?,?)", (identity, challenge_id))
                    db.execute("UPDATE counters SET sign_count=? WHERE credential_hash=?", (proof.new_sign_count, credential))
                    db.execute("UPDATE challenges SET state='consumed' WHERE challenge_id=?", (challenge_id,))
                    db.execute("UPDATE meta SET last_time=?", (now,))
            if denial is not None:
                raise AuthorityStateDenied(denial)
            return ConsumptionReceipt(challenge_id, "consumed", None, row[0], package, proof.new_sign_count, proof.decision)
        except AuthorityStateDenied:
            raise
        except Exception:
            raise AuthorityStateDenied("state_invalid") from None

    def inspect(self, challenge_id: str) -> StateOutcome:
        """Read digest-only state; an absent receipt never establishes nonconsumption."""
        try:
            _uuid(challenge_id)
            with self._transaction() as (db, _):
                row = db.execute("""SELECT c.state,c.reason,c.binding_hash,s.package_hash,s.sign_count,s.decision
                    FROM challenges c LEFT JOIN consumptions s USING(challenge_id)
                    WHERE c.challenge_id=?""", (challenge_id,)).fetchone()
                _check(row is not None, "state_binding_denied")
            return StateOutcome(challenge_id, *row)
        except AuthorityStateDenied:
            raise
        except Exception:
            raise AuthorityStateDenied("state_invalid") from None

    def consume_scope(self, *args, **kwargs) -> NoReturn:
        """Deny unsupported fresh-scope join; never manufacture a post-scope count."""
        raise AuthorityStateDenied("state_scope_join_unsupported")
