"""Schema-2 local enrollment/scope/consent lineage with one credential counter."""

from __future__ import annotations

from dataclasses import asdict, dataclass, fields, replace
import hashlib
import secrets
from typing import TYPE_CHECKING
from uuid import uuid4

from fabric_delivery_authority_state import _state as base

if TYPE_CHECKING:
    from fabric_delivery_authority import AuthorityContext, ScopeVerificationBundle
    from fabric_delivery_enrollment import EnrollmentCeremony, EnrollmentProofEvidence


_SQL = {
    **base._SQL,
    "enrollment_ceremonies": """CREATE TABLE enrollment_ceremonies (
        ceremony_id TEXT PRIMARY KEY, logical_hash TEXT NOT NULL UNIQUE,
        record BLOB NOT NULL, creation BLOB,
        state TEXT NOT NULL CHECK(state IN ('pending','created','denied','consumed')),
        reason TEXT, evidence BLOB, evidence_digest TEXT UNIQUE
    )""",
    "candidates": """CREATE TABLE candidates (
        ceremony_id TEXT PRIMARY KEY, credential_hash TEXT NOT NULL UNIQUE,
        key_hash TEXT NOT NULL UNIQUE, initial_count INTEGER NOT NULL CHECK(initial_count BETWEEN 1 AND 4294967295),
        FOREIGN KEY(ceremony_id) REFERENCES enrollment_ceremonies(ceremony_id)
    )""",
    "scope_challenges": """CREATE TABLE scope_challenges (
        challenge_id TEXT PRIMARY KEY, logical_hash TEXT NOT NULL UNIQUE,
        ceremony_id TEXT NOT NULL, payload BLOB NOT NULL,
        policy_hash TEXT NOT NULL, enrollment_hash TEXT NOT NULL,
        enrollment_record_hash TEXT NOT NULL, credential_hash TEXT NOT NULL,
        pre_count INTEGER NOT NULL, record BLOB NOT NULL, expires_at INTEGER NOT NULL,
        state TEXT NOT NULL CHECK(state IN ('pending','denied','consumed')), reason TEXT,
        FOREIGN KEY(ceremony_id) REFERENCES candidates(ceremony_id)
    )""",
    "scopes": """CREATE TABLE scopes (
        challenge_id TEXT PRIMARY KEY, package_hash TEXT NOT NULL UNIQUE,
        evidence_hash TEXT NOT NULL UNIQUE, seal_hash TEXT NOT NULL UNIQUE,
        scope_id TEXT NOT NULL UNIQUE, evidence_id TEXT NOT NULL UNIQUE,
        pre_count INTEGER NOT NULL, post_count INTEGER NOT NULL, consumed_at INTEGER NOT NULL,
        FOREIGN KEY(challenge_id) REFERENCES scope_challenges(challenge_id)
    )""",
    "scope_terminal_ids": """CREATE TABLE scope_terminal_ids (
        identity TEXT PRIMARY KEY, challenge_id TEXT NOT NULL,
        FOREIGN KEY(challenge_id) REFERENCES scopes(challenge_id)
    )""",
}


def _records():
    from fabric_delivery_authority._records import _b64, _bytes, _data, _hash, _json
    return _b64, _bytes, _data, _hash, _json


def _scope_hash(scope) -> str:
    return base._hash([
        base._raw_hash(scope.policy_jws.encode()),
        base._raw_hash(scope.enrollment_jws.encode()),
        base._raw_hash(scope.input_seal_jws.encode()),
        base._raw_hash(scope.scope_evidence), base._raw_hash(scope.input_bytes),
    ])


def _ceremony_bytes(ceremony) -> bytes:
    encode, _, _, _, _ = _records()
    record = asdict(ceremony)
    for name in ("user_handle", "creation_nonce", "confirmation_nonce"):
        record[name] = encode(record[name])
    return base._canonical(record)


def _ceremony(raw: bytes):
    from fabric_delivery_enrollment import EnrollmentCeremony, creation_challenge
    _, decode, _, _, strict = _records()
    record = strict(raw)
    base._check(set(record) == {field.name for field in fields(EnrollmentCeremony)})
    base._check(base._canonical(record) == raw)
    for name, maximum in (("user_handle", 64), ("creation_nonce", 32), ("confirmation_nonce", 32)):
        record[name] = decode(record[name], maximum)
    ceremony = EnrollmentCeremony(**record)
    creation_challenge(ceremony)
    return ceremony


def _candidate_identity(proof: dict) -> tuple[str, str]:
    _, decode, _, _, _ = _records()
    return (
        base._hash([proof["rp_id"], proof["credential_id"]]),
        base._raw_hash(decode(proof["credential_public_key_cose"], 77)),
    )


@dataclass(frozen=True)
class PreparedEnrollment:
    """Locally committed nonces; declared identity and custody stay unverified."""

    ceremony_id: str
    ceremony: EnrollmentCeremony
    creation_challenge: bytes


@dataclass(frozen=True)
class ScopeConsumption:
    """Known local scope predecessor, not a grant or authenticated human."""

    challenge_id: str
    package_digest: str
    pre_count: int
    post_count: int

    @property
    def execution_enabled(self) -> bool:
        return False


class CeremonyStateStore(base.AuthorityStateStore):
    """Separate schema-2 store; no migration or authority-facing model interface."""

    _sql = _SQL
    _app = 0x46444353
    _version = 2
    _guard_prefix = "FDOAUTHSTATE2:"

    def prepare_enrollment(self, prototype: EnrollmentCeremony) -> PreparedEnrollment:
        """Persist two fresh nonces before returning a creation challenge.

        Parameters
        ----------
        prototype : EnrollmentCeremony
            Proposed assignment/profile/window, not an authenticated identity.
            Supplied nonces are replaced with independent store-generated bytes.
        """
        from fabric_delivery_enrollment import EnrollmentCeremony, creation_challenge
        base._check(type(prototype) is EnrollmentCeremony, "state_binding_denied")
        with self._transaction() as (db, marker):
            now = base._now()
            base._check(now >= db.execute("SELECT last_time FROM meta").fetchone()[0], "state_expired")
            base._check(type(prototype.expires_at) is int and now < prototype.expires_at <= now + 300, "state_expired")
            ceremony = replace(
                prototype, issued_at=now, creation_nonce=secrets.token_bytes(32),
                confirmation_nonce=secrets.token_bytes(32),
            )
            challenge = creation_challenge(ceremony)
            logical = base._hash([
                ceremony.installation_id, ceremony.solution_id,
                ceremony.assignment_id, ceremony.assigned_human_id,
            ])
            base._check(db.execute("SELECT 1 FROM enrollment_ceremonies WHERE logical_hash=?", (logical,)).fetchone() is None, "state_replayed")
            base._check(db.execute("SELECT count(*) FROM enrollment_ceremonies").fetchone()[0] < 512, "state_capacity")
            identifier = str(uuid4())
            base._check(base._now() == now, "state_expired")
            self._arm(marker)
            db.execute("INSERT INTO enrollment_ceremonies VALUES (?,?,?,NULL,'pending',NULL,NULL,NULL)", (
                identifier, logical, _ceremony_bytes(ceremony),
            ))
            db.execute("UPDATE meta SET last_time=?", (now,))
        return PreparedEnrollment(identifier, ceremony, challenge)

    def prepare_enrollment_confirmation(self, ceremony_id: str, creation: bytes) -> bytes:
        """Bind one exact raw creation response before confirmation presentation."""
        from fabric_delivery_enrollment import EnrollmentDenied, confirmation_challenge
        base._uuid(ceremony_id)
        denial = None
        with self._transaction() as (db, marker):
            row = db.execute("SELECT record,state FROM enrollment_ceremonies WHERE ceremony_id=?", (ceremony_id,)).fetchone()
            base._check(row is not None, "state_binding_denied")
            base._check(row[1] == "pending", "state_replayed")
            self._arm(marker)
            try:
                ceremony = _ceremony(row[0])
                now = base._now()
                base._check(now >= db.execute("SELECT last_time FROM meta").fetchone()[0], "state_expired")
                base._check(ceremony.issued_at <= now < ceremony.expires_at, "state_expired")
                challenge = confirmation_challenge(ceremony, creation)
                base._check(base._now() == now, "state_expired")
            except (EnrollmentDenied, base.AuthorityStateDenied, ValueError, TypeError, KeyError):
                denial = "state_crypto_denied"
            if denial:
                db.execute("UPDATE enrollment_ceremonies SET state='denied',reason=? WHERE ceremony_id=?", (denial, ceremony_id))
            else:
                db.execute("UPDATE enrollment_ceremonies SET state='created',creation=? WHERE ceremony_id=?", (creation, ceremony_id))
            db.execute("UPDATE meta SET last_time=max(last_time,?)", (base._now(),))
        if denial:
            raise base.AuthorityStateDenied(denial)
        return challenge

    def consume_enrollment(
        self, ceremony_id: str, confirmation: bytes, *, now: int,
        clock_uncertainty_seconds: int,
    ) -> EnrollmentProofEvidence:
        """Reverify both stored creation and signed confirmation inside the lock.

        This persists a candidate baseline only. Root-pinned scope verification
        must later match its exact evidence, assignment, key and initial count.
        """
        from fabric_delivery_enrollment import EnrollmentDenied, verify_enrollment_proof
        _, _, _, _, strict = _records()
        base._uuid(ceremony_id)
        denial = None
        with self._transaction() as (db, marker):
            row = db.execute("SELECT record,creation,state FROM enrollment_ceremonies WHERE ceremony_id=?", (ceremony_id,)).fetchone()
            base._check(row is not None, "state_binding_denied")
            base._check(row[2] == "created", "state_replayed")
            self._arm(marker)
            try:
                base._check(type(now) is int and now == base._now(), "state_expired")
                base._check(now >= db.execute("SELECT last_time FROM meta").fetchone()[0], "state_expired")
                proof = verify_enrollment_proof(
                    _ceremony(row[0]), row[1], confirmation,
                    now=now, clock_uncertainty_seconds=clock_uncertainty_seconds,
                )
                base._check(base._now() == now, "state_expired")
                encoded = proof.to_json().encode()
                record = strict(encoded)
                credential, key = _candidate_identity(record)
                base._check(db.execute("SELECT 1 FROM candidates WHERE credential_hash=? OR key_hash=?", (credential, key)).fetchone() is None, "state_counter_denied")
            except (EnrollmentDenied, base.AuthorityStateDenied, ValueError, TypeError, KeyError):
                denial = "state_crypto_denied"
            if denial:
                db.execute("UPDATE enrollment_ceremonies SET state='denied',reason=? WHERE ceremony_id=?", (denial, ceremony_id))
            else:
                db.execute("INSERT INTO candidates VALUES (?,?,?,?)", (
                    ceremony_id, credential, key, proof.verified_confirmation_sign_count,
                ))
                db.execute("UPDATE enrollment_ceremonies SET state='consumed',evidence=?,evidence_digest=? WHERE ceremony_id=?", (
                    encoded, base._raw_hash(encoded), ceremony_id,
                ))
            db.execute("UPDATE meta SET last_time=max(last_time,?)", (base._now(),))
        if denial:
            raise base.AuthorityStateDenied(denial)
        return proof

    def prepare_scope(
        self, ceremony_id: str, payload: bytes, *, policy_jws: str,
        enrollment_jws: str, session_digest: str, expires_at: int,
    ) -> base.PreparedChallenge:
        """Persist an inert pre-dispatch scope nonce; no run or seal is invented."""
        encode, _, data, digest, strict = _records()
        base._uuid(ceremony_id)
        proposed = data("scope_payload", payload)
        policy = base._signed_record(policy_jws, "policy")
        enrollment = base._signed_record(enrollment_jws, "enrollment")
        with self._transaction() as (db, marker):
            now = base._now()
            base._check(now >= db.execute("SELECT last_time FROM meta").fetchone()[0], "state_expired")
            candidate = db.execute("""SELECT c.credential_hash,c.key_hash,c.initial_count,e.evidence,e.evidence_digest
                FROM candidates c JOIN enrollment_ceremonies e USING(ceremony_id)
                WHERE c.ceremony_id=? AND e.state='consumed'""", (ceremony_id,)).fetchone()
            base._check(candidate is not None, "state_binding_denied")
            proof = strict(candidate[3])
            credential, key, enrolled, epoch = base._credential(enrollment)
            base._check((credential, key) == candidate[:2], "state_counter_denied")
            base._check(enrollment["initial_sign_count"] == candidate[2], "state_counter_denied")
            base._check(enrollment["operator_ceremony_digest"] == candidate[4], "state_binding_denied")
            base._check(proof["verified_at"] <= enrollment["created_at"] <= now, "state_expired")
            for name in ("installation_id", "solution_id", "rp_id", "origin"):
                base._check(enrollment[name] == proof[name], "state_binding_denied")
            base._check(enrollment["github_user_id"] == proof["assigned_human_id"], "state_binding_denied")
            base._check(enrollment["user_handle"] == proof["user_handle"], "state_binding_denied")
            base._check(proposed["enrollment_digest"] == enrolled and proposed["enrollment_epoch"] == epoch, "state_binding_denied")
            base._check(proposed["authority_policy_digest"] == digest(policy), "state_binding_denied")
            base._check(proposed["github_user_id"] == enrollment["github_user_id"], "state_binding_denied")
            counter = db.execute("SELECT key_hash,enrollment_hash,epoch,sign_count FROM counters WHERE credential_hash=?", (credential,)).fetchone()
            if counter is None:
                pre_count = candidate[2]
            else:
                base._check(counter[:3] == (key, enrolled, epoch), "state_counter_denied")
                pre_count = counter[3]
            base._check(type(expires_at) is int and now < expires_at <= min(
                now + policy["challenge_lifetime_seconds"], proposed["expires_at"],
                policy["expires_at"], enrollment["expires_at"],
            ), "state_expired")
            nonce = secrets.token_bytes(32)
            challenge = {
                "schema_version": 1, "challenge_id": str(uuid4()), "domain": "FDO/scope/v1",
                "nonce": encode(nonce),
                "challenge_bytes": encode(hashlib.sha256(b"FDO/scope/v1\0" + nonce + b"\0" + base._canonical(proposed)).digest()),
                "payload_digest": digest(proposed), "session_digest": session_digest,
                "enrollment_digest": enrolled, "created_at": now,
                "expires_at": expires_at, "state": "created",
            }
            raw = base._canonical(challenge)
            data("challenge", raw)
            logical = digest([
                "FDO/scope/v1", enrollment["installation_id"], enrollment["solution_id"],
                proposed["registry_request"]["manifest"]["request_id"],
            ])
            base._check(db.execute("SELECT 1 FROM scope_challenges WHERE logical_hash=?", (logical,)).fetchone() is None, "state_replayed")
            base._check(db.execute("SELECT count(*) FROM scope_challenges").fetchone()[0] < 512, "state_capacity")
            base._check(base._now() == now, "state_expired")
            self._arm(marker)
            db.execute("INSERT INTO scope_challenges VALUES (?,?,?,?,?,?,?,?,?,?,?,'pending',NULL)", (
                challenge["challenge_id"], logical, ceremony_id, base._canonical(proposed),
                base._raw_hash(policy_jws.encode()), base._raw_hash(enrollment_jws.encode()),
                enrolled, credential, pre_count, raw, expires_at,
            ))
            db.execute("UPDATE meta SET last_time=?", (now,))
        return base.PreparedChallenge(challenge["challenge_id"], raw, logical)

    def consume_fresh_scope(
        self, challenge_id: str, scope: ScopeVerificationBundle, context: AuthorityContext,
    ) -> ScopeConsumption:
        """Fully verify the exact registered run and fresh signature under lock."""
        from fabric_delivery_authority import AuthorityContext, AuthorityDenied, ScopeVerificationBundle, verify_fresh_scope
        _, _, data, digest, _ = _records()
        base._uuid(challenge_id)
        denial = None
        with self._transaction() as (db, marker):
            row = db.execute("""SELECT ceremony_id,payload,policy_hash,enrollment_hash,enrollment_record_hash,
                credential_hash,pre_count,record,expires_at,state FROM scope_challenges WHERE challenge_id=?""", (challenge_id,)).fetchone()
            base._check(row is not None, "state_binding_denied")
            base._check(row[9] == "pending", "state_replayed")
            self._arm(marker)
            try:
                base._check(type(scope) is ScopeVerificationBundle and type(context) is AuthorityContext, "state_binding_denied")
                now = self._clock(db, context)
                base._check(now + context.clock_uncertainty_seconds < row[8], "state_expired")
                base._check(context.scope_challenge == row[7], "state_binding_denied")
                base._check(base._raw_hash(scope.policy_jws.encode()) == row[2], "state_binding_denied")
                base._check(base._raw_hash(scope.enrollment_jws.encode()) == row[3], "state_binding_denied")
                evidence = data("scope_evidence", scope.scope_evidence)
                base._check(base._canonical(evidence["scope_payload"]) == row[1], "state_binding_denied")
                seal = base._signed_record(scope.input_seal_jws, "input_seal")
                base._check(db.execute("""SELECT 1 FROM scopes
                    WHERE evidence_hash=? OR seal_hash=? OR scope_id=? OR evidence_id=?""", (
                    digest(evidence), digest(seal), evidence["scope_payload"]["scope_id"],
                    evidence["evidence_id"],
                )).fetchone() is None, "state_replayed")
                enrollment = base._signed_record(scope.enrollment_jws, "enrollment")
                credential, key, enrolled, epoch = base._credential(enrollment)
                base._check((enrolled, credential) == (row[4], row[5]), "state_binding_denied")
                counter = db.execute("SELECT key_hash,enrollment_hash,epoch,sign_count FROM counters WHERE credential_hash=?", (credential,)).fetchone()
                if counter is None:
                    candidate = db.execute("SELECT credential_hash,key_hash,initial_count FROM candidates WHERE ceremony_id=?", (row[0],)).fetchone()
                    base._check(candidate == (credential, key, row[6]), "state_counter_denied")
                else:
                    base._check(counter == (key, enrolled, epoch, row[6]), "state_counter_denied")
                base._check(context.prior_scope_sign_count == context.current_sign_count == row[6], "state_counter_denied")
                terminal = frozenset(r[0] for r in db.execute(
                    "SELECT identity FROM terminal_ids UNION SELECT identity FROM scope_terminal_ids"
                ))
                base._check(type(context.used_ids) is frozenset and len(terminal | context.used_ids) <= 4096, "state_capacity")
                verified = verify_fresh_scope(scope, replace(context, used_ids=terminal | context.used_ids))
                self._clock(db, context)
                base._check(type(verified.new_sign_count) is int and verified.new_sign_count > row[6], "state_counter_denied")
            except (AuthorityDenied, base.AuthorityStateDenied, ValueError, TypeError, KeyError):
                denial = "state_crypto_denied"
            if denial:
                db.execute("UPDATE scope_challenges SET state='denied',reason=? WHERE challenge_id=?", (denial, challenge_id))
            else:
                package = _scope_hash(scope)
                db.execute("INSERT INTO scopes VALUES (?,?,?,?,?,?,?,?,?)", (
                    challenge_id, package, digest(evidence), digest(seal),
                    evidence["scope_payload"]["scope_id"], evidence["evidence_id"],
                    row[6], verified.new_sign_count, now,
                ))
                challenge = data("challenge", row[7])
                for identity in sorted({challenge_id, digest(challenge), evidence["scope_payload"]["upload_id"]}):
                    db.execute("INSERT INTO scope_terminal_ids VALUES (?,?)", (identity, challenge_id))
                if counter is None:
                    db.execute("INSERT INTO counters VALUES (?,?,?,?,?)", (credential, key, enrolled, epoch, verified.new_sign_count))
                else:
                    db.execute("UPDATE counters SET sign_count=? WHERE credential_hash=?", (verified.new_sign_count, credential))
                db.execute("UPDATE scope_challenges SET state='consumed' WHERE challenge_id=?", (challenge_id,))
            db.execute("UPDATE meta SET last_time=max(last_time,?)", (base._now(),))
        if denial:
            raise base.AuthorityStateDenied(denial)
        return ScopeConsumption(challenge_id, package, row[6], verified.new_sign_count)

    def _scope_predecessor(self, db, scope, context) -> None:
        row = db.execute("SELECT pre_count,post_count FROM scopes WHERE package_hash=?", (_scope_hash(scope),)).fetchone()
        base._check(row is not None, "state_binding_denied")
        base._check(context.prior_scope_sign_count == row[0] and row[1] <= context.current_sign_count, "state_counter_denied")

    def inspect_enrollment(self, ceremony_id: str) -> base.StateOutcome:
        """Read digest/count status only; no reset, adoption or key export."""
        base._uuid(ceremony_id)
        with self._transaction() as (db, _):
            row = db.execute("""SELECT e.state,e.reason,e.record,e.evidence_digest,c.initial_count
                FROM enrollment_ceremonies e LEFT JOIN candidates c USING(ceremony_id)
                WHERE e.ceremony_id=?""", (ceremony_id,)).fetchone()
            base._check(row is not None, "state_binding_denied")
        return base.StateOutcome(ceremony_id, row[0], row[1], base._raw_hash(row[2]), row[3], row[4])

    def inspect_scope(self, challenge_id: str) -> base.StateOutcome:
        """Read stored scope status; an absent receipt never permits retry."""
        base._uuid(challenge_id)
        with self._transaction() as (db, _):
            row = db.execute("""SELECT c.state,c.reason,c.logical_hash,s.package_hash,s.post_count
                FROM scope_challenges c LEFT JOIN scopes s USING(challenge_id)
                WHERE c.challenge_id=?""", (challenge_id,)).fetchone()
            base._check(row is not None, "state_binding_denied")
        return base.StateOutcome(challenge_id, *row)
