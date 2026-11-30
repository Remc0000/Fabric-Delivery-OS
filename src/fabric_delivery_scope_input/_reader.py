"""Join unchanged signed scope verification to actual guarded private bytes."""

from __future__ import annotations

from dataclasses import asdict, dataclass, replace
import json
import time
from typing import Callable

from fabric_delivery_authority import (
    AuthorityContext, AuthorityDenied, AuthorityEvidence, AuthorityKeyPin,
    ScopeVerificationBundle, verify_scope,
)
from fabric_delivery_authority._records import MAX_JSON_BYTES, _hash
from fabric_delivery_authority._schemas import DIGEST, TIME, validate
from fabric_delivery_authority_state._state import AuthorityStateDenied, _canonical, _signed_record
from fabric_delivery_input_objects import FrozenInputReference, InputObjectDenied, PrivateInputObjectStore


class StoredScopeInputDenied(ValueError):
    """Sanitized refusal without private bytes, IDs, tokens or paths."""


def _check(condition: bool, reason: str) -> None:
    if not condition:
        raise StoredScopeInputDenied(reason)


def _observe(clock: Callable[[], int]) -> int:
    try:
        now = clock()
        validate(now, TIME)
        return now
    except Exception:
        raise StoredScopeInputDenied("stored_scope_clock_denied") from None


@dataclass(frozen=True)
class StoredScopeInput:
    """Private bytes and inert evidence, not fresh consumption or authority."""

    input_bytes: bytes
    reference_digest: str
    input_snapshot_digest: str
    scope_evidence: AuthorityEvidence
    expires_at: int

    @property
    def execution_enabled(self) -> bool:
        return False

    @property
    def requires_reverification(self) -> bool:
        return True

    def to_json(self) -> str:
        return _canonical({
            "schema_version": 1, "reference_digest": self.reference_digest,
            "input_snapshot_digest": self.input_snapshot_digest,
            "scope_evidence": json.loads(self.scope_evidence.to_json()),
            "input_byte_count": len(self.input_bytes), "expires_at": self.expires_at,
            "execution_enabled": False, "requires_reverification": True,
            "fresh_scope_consumption_or_grant": False,
        }).decode()


def read_stored_scope(
    store: PrivateInputObjectStore, reference: FrozenInputReference,
    bundle: ScopeVerificationBundle, context: AuthorityContext,
    *, clock: Callable[[], int] | None = None,
) -> StoredScopeInput:
    """Reverify a historical signed scope and bind its actual private object.

    Raw bundle/context and protected successful reference/snapshot are mandatory.
    Supplied context, keys and clocks are not authenticated by this composition.
    No fresh assertion is consumed and no issuer, ledger or worker is called.
    """
    _check(type(store) is PrivateInputObjectStore and type(reference) is FrozenInputReference
           and type(bundle) is ScopeVerificationBundle and type(context) is AuthorityContext,
           "stored_scope_invalid")
    _check(clock is None or callable(clock), "stored_scope_clock_denied")
    _check(type(context.keys) is tuple and all(type(key) is AuthorityKeyPin for key in context.keys)
           and type(context.used_ids) is frozenset, "stored_scope_invalid")
    _check(all(type(getattr(bundle, name)) is str and 1 <= len(getattr(bundle, name)) <= MAX_JSON_BYTES
               for name in ("policy_jws", "enrollment_jws", "input_seal_jws"))
           and type(bundle.scope_evidence) is bytes and 1 <= len(bundle.scope_evidence) <= MAX_JSON_BYTES
           and type(bundle.input_bytes) is bytes and 1 <= len(bundle.input_bytes) <= 65536,
           "stored_scope_invalid")
    try:
        reference = FrozenInputReference(**asdict(reference))
        bundle = replace(bundle)
        context = replace(context, keys=tuple(replace(key) for key in context.keys),
                          used_ids=frozenset(context.used_ids))
    except (ValueError, TypeError):
        raise StoredScopeInputDenied("stored_scope_invalid") from None
    observer = clock if clock is not None else (lambda: time.time_ns() // 1_000_000_000)
    started = _observe(observer)
    _check(type(context.now) is int and started == context.now, "stored_scope_clock_denied")
    try:
        snapshot = store.snapshot_digest
        validate(snapshot, DIGEST)
        raw = store.read(reference)
        _check(raw == bundle.input_bytes, "stored_scope_binding_denied")
        proof = verify_scope(bundle, context)
        # Extraction is safe only AFTER verification of this immutable token.
        seal = _signed_record(bundle.input_seal_jws, "input_seal")
        _check(proof.kind == "scope" and proof.record_digest == _hash(seal)
               and seal["storage_object_id"] == reference.storage_object_id
               and seal["request_id"] == reference.request_id
               and seal["input_digest"] == reference.input_digest
               and seal["input_byte_count"] == reference.input_byte_count
               and reference.created_at <= seal["created_at"]
               and seal["expires_at"] <= reference.expires_at,
               "stored_scope_binding_denied")
        _check(store.read(reference) == raw and store.snapshot_digest == snapshot,
               "stored_scope_drift_denied")
    except InputObjectDenied:
        raise StoredScopeInputDenied("stored_scope_input_denied") from None
    except AuthorityDenied:
        raise StoredScopeInputDenied("stored_scope_crypto_denied") from None
    except StoredScopeInputDenied:
        raise
    except (AuthorityStateDenied, ValueError, TypeError, KeyError, AttributeError):
        raise StoredScopeInputDenied("stored_scope_invalid") from None
    ended = _observe(observer)
    deadline = min(reference.expires_at, proof.expires_at, context.snapshot_expires_at)
    _check(started <= ended <= started + 30
           and ended + context.clock_uncertainty_seconds < deadline,
           "stored_scope_expired")
    return StoredScopeInput(raw, reference.digest, snapshot, proof, deadline)
