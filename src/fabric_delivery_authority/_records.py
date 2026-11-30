"""Bounded parsing and inert records. None authenticates a caller or grants."""

from __future__ import annotations

import base64
from dataclasses import dataclass
import json
import re

from fabric_delivery_core.authorization import _canonical, sha256_digest
from fabric_delivery_core.request_registry import RegistryRequest

from ._schemas import SCHEMAS, validate


REASONS = frozenset({
    "authority_invalid_record", "authority_invalid_context", "authority_dependency_unavailable",
    "authority_signature_invalid", "authority_pin_mismatch", "authority_binding_mismatch",
    "authority_expired", "authority_replayed", "authority_assurance_missing",
    "authority_webauthn_denied", "authority_counter_denied", "authority_execution_unsupported",
})
MAX_JSON_BYTES = 262144


class AuthorityDenied(Exception):
    """Sanitized closed denial; never expose input, key, URL or library errors."""

    def __init__(self, reason: str) -> None:
        self.reason = reason if type(reason) is str and reason in REASONS else "authority_invalid_record"
        super().__init__(self.reason)


def _unique(pairs: list) -> dict:
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result


def _invalid_number(_: str) -> None:
    raise ValueError("unsupported JSON number")


def _json(raw: bytes | str, maximum: int = MAX_JSON_BYTES) -> dict:
    if type(raw) is str:
        raw = raw.encode("utf-8", errors="strict")
    if type(raw) is not bytes or not 1 <= len(raw) <= maximum or raw.startswith(b"\xef\xbb\xbf"):
        raise ValueError("bounded UTF-8 JSON required")
    value = json.loads(
        raw.decode("utf-8", errors="strict"), object_pairs_hook=_unique,
        parse_float=_invalid_number, parse_constant=_invalid_number,
    )
    if type(value) is not dict:
        raise ValueError("object required")
    return value


def _bytes(value: object, maximum: int = 4096) -> bytes:
    if type(value) is not str or re.fullmatch(r"[A-Za-z0-9_-]+", value) is None:
        raise ValueError("canonical base64url required")
    if len(value) > (maximum * 4 + 2) // 3:
        raise ValueError("base64url bound")
    raw = base64.b64decode(value + "=" * (-len(value) % 4), altchars=b"-_", validate=True)
    if not raw or len(raw) > maximum or _b64(raw) != value:
        raise ValueError("base64url canonicality")
    return raw


def _b64(value: bytes) -> str:
    return base64.urlsafe_b64encode(value).decode("ascii").rstrip("=")


def _canonical_bytes(value: object) -> bytes:
    return _canonical(value).encode("utf-8")


def _hash(value: object) -> str:
    return sha256_digest(_canonical_bytes(value))


def _data(kind: str, raw: bytes | str) -> dict:
    if type(kind) is not str or kind not in SCHEMAS:
        raise ValueError("unknown record")
    value = _json(raw)
    validate(value, SCHEMAS[kind])
    if kind == "registry_request":
        RegistryRequest.from_json(_canonical(value))
    if kind == "run_link":
        ref = value["trusted_ref"]
        if ".." in ref or "//" in ref or any(p in ("", ".", "..") for p in ref.split("/")):
            raise ValueError("unsupported branch")
        if int(value["repository_owner_id"]) > 2**63 - 1:
            raise ValueError("owner ID range")
    return value


@dataclass(frozen=True)
class AuthorityRecord:
    """Canonical immutable parsed bytes; explicitly not verified evidence."""

    kind: str
    canonical_bytes: bytes

    @property
    def digest(self) -> str:
        return sha256_digest(self.canonical_bytes)


def parse_record(kind: str, raw: bytes | str) -> AuthorityRecord:
    """Parse a strict versioned record without crypto, IO or authority.

    Parameters
    ----------
    kind : str
        One of the documented fixed record kinds.
    raw : bytes or str
        Bounded UTF-8 JSON. Duplicate, unknown and missing fields are refused.

    Returns
    -------
    AuthorityRecord
        Immutable canonical bytes and digest; not authentication.

    Raises
    ------
    AuthorityDenied
        Closed parse denial, never the private value or underlying exception.
    """
    try:
        return AuthorityRecord(kind, _canonical_bytes(_data(kind, raw)))
    except Exception:
        raise AuthorityDenied("authority_invalid_record") from None
