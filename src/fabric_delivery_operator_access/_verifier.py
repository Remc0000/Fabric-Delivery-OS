"""Bounded Microsoft Entra v2 delegated API token checks against supplied pins."""

from __future__ import annotations

import base64
import binascii
from dataclasses import asdict, dataclass
import hashlib
from importlib.metadata import PackageNotFoundError, version
import json
import re
from typing import Literal
from uuid import UUID


Purpose = Literal["enrollment", "scope", "execution_confirmation", "cancellation"]
_PURPOSES = ("enrollment", "scope", "execution_confirmation", "cancellation")
_REASONS = frozenset({
    "operator_invalid_policy", "operator_invalid_token", "operator_pin_denied",
    "operator_signature_denied", "operator_claim_denied", "operator_expired",
    "operator_dependency_missing",
})


class OperatorAccessDenied(ValueError):
    """Closed nonsecret denial; no token, key, identity or URL is returned."""

    def __init__(self, reason: str):
        self.reason = reason if reason in _REASONS else "operator_invalid_token"
        super().__init__(self.reason)


def _check(condition: bool, reason: str) -> None:
    if not condition:
        raise OperatorAccessDenied(reason)


def _digest(data: bytes) -> str:
    return "sha256:" + hashlib.sha256(data).hexdigest()


def _canonical(value: object) -> bytes:
    return json.dumps(value, separators=(",", ":"), sort_keys=True, ensure_ascii=True, allow_nan=False).encode()


def _guid(value: object) -> bool:
    if type(value) is not str:
        return False
    try:
        return str(UUID(value)) == value and UUID(value).int != 0
    except ValueError:
        return False


def _decode(segment: str, limit: int) -> bytes:
    _check(bool(re.fullmatch(r"[A-Za-z0-9_-]+", segment)), "operator_invalid_token")
    try:
        data = base64.b64decode(segment + "=" * (-len(segment) % 4), altchars=b"-_", validate=True)
    except (ValueError, binascii.Error):
        raise OperatorAccessDenied("operator_invalid_token") from None
    _check(len(data) <= limit, "operator_invalid_token")
    _check(base64.urlsafe_b64encode(data).rstrip(b"=").decode() == segment, "operator_invalid_token")
    return data


def _json(raw: bytes) -> dict:
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise ValueError("Duplicate key")
            result[key] = value
        return result

    def invalid_constant(value):
        raise ValueError("Invalid JSON constant")

    try:
        _check(not raw.startswith(b"\xef\xbb\xbf"), "operator_invalid_token")
        value = json.loads(raw.decode("utf-8"), object_pairs_hook=pairs, parse_constant=invalid_constant)
    except (ValueError, UnicodeError, RecursionError):
        raise OperatorAccessDenied("operator_invalid_token") from None
    _check(type(value) is dict, "operator_invalid_token")
    return value


@dataclass(frozen=True)
class OperatorSigningKey:
    """Externally authenticated public signing pin; no resolver or key URL."""

    kid: str
    spki: bytes


@dataclass(frozen=True)
class OperatorAccessPolicy:
    """Protected proposed policy, not proof of registration, custody or consent."""

    tenant_id: str
    api_client_id: str
    browser_client_id: str
    allowed_object_ids: frozenset[str]
    signing_keys: tuple[OperatorSigningKey, ...]
    purpose_scopes: tuple[str, str, str, str]
    snapshot_created_at: int
    snapshot_expires_at: int
    max_token_age_seconds: int
    clock_uncertainty_seconds: int


@dataclass(frozen=True)
class OperatorAccessEvidence:
    """A checked token under supplied pins; no GitHub mapping or human decision."""

    policy_digest: str
    token_digest: str
    principal_digest: str
    purpose: Purpose
    required_scope: str
    verified_at: int
    expires_at: int

    @property
    def execution_enabled(self) -> bool:
        return False

    def to_json(self) -> str:
        return _canonical({
            **asdict(self), "execution_enabled": False,
            "unknown": [
                "policy_and_key_provenance", "current_clock_health",
                "live_app_registration_and_consent", "browser_session_and_csrf",
                "github_identity_mapping", "human_transaction_intent",
                "webauthn_custody", "live_ingress_and_grant_conversion",
            ],
        }).decode()


def _policy(policy: OperatorAccessPolicy, now: int) -> dict:
    _check(type(policy) is OperatorAccessPolicy, "operator_invalid_policy")
    _check(all(_guid(value) for value in (
        policy.tenant_id, policy.api_client_id, policy.browser_client_id,
    )), "operator_invalid_policy")
    _check(policy.api_client_id != policy.browser_client_id, "operator_invalid_policy")
    _check(type(policy.allowed_object_ids) is frozenset and 1 <= len(policy.allowed_object_ids) <= 64, "operator_invalid_policy")
    _check(all(_guid(value) for value in policy.allowed_object_ids), "operator_invalid_policy")
    _check(type(policy.signing_keys) is tuple and 1 <= len(policy.signing_keys) <= 8, "operator_invalid_policy")
    _check(all(
        type(key) is OperatorSigningKey and type(key.kid) is str
        and re.fullmatch(r"[A-Za-z0-9_-]{1,128}", key.kid) is not None
        and type(key.spki) is bytes and 1 <= len(key.spki) <= 8192
        for key in policy.signing_keys
    ), "operator_invalid_policy")
    _check(len({key.kid for key in policy.signing_keys}) == len(policy.signing_keys), "operator_invalid_policy")
    _check(len({key.spki for key in policy.signing_keys}) == len(policy.signing_keys), "operator_invalid_policy")
    _check(type(policy.purpose_scopes) is tuple and len(policy.purpose_scopes) == 4, "operator_invalid_policy")
    _check(all(type(scope) is str and re.fullmatch(r"[A-Za-z][A-Za-z0-9_.-]{0,63}", scope) for scope in policy.purpose_scopes), "operator_invalid_policy")
    _check(len(set(policy.purpose_scopes)) == 4, "operator_invalid_policy")
    for value in (now, policy.snapshot_created_at, policy.snapshot_expires_at):
        _check(type(value) is int and 0 <= value < 2**63, "operator_invalid_policy")
    _check(type(policy.max_token_age_seconds) is int and 1 <= policy.max_token_age_seconds <= 3600, "operator_invalid_policy")
    _check(type(policy.clock_uncertainty_seconds) is int and 0 <= policy.clock_uncertainty_seconds <= 5, "operator_invalid_policy")
    u = policy.clock_uncertainty_seconds
    _check(policy.snapshot_created_at <= now - u and now + u < policy.snapshot_expires_at <= policy.snapshot_created_at + 3600, "operator_expired")
    return {
        "tenant_id": policy.tenant_id, "api_client_id": policy.api_client_id,
        "browser_client_id": policy.browser_client_id,
        "allowed_object_ids": sorted(policy.allowed_object_ids),
        "signing_keys": sorted([
            {"kid": key.kid, "spki_digest": _digest(key.spki)} for key in policy.signing_keys
        ], key=lambda key: key["kid"]),
        "purpose_scopes": list(policy.purpose_scopes),
        "snapshot_created_at": policy.snapshot_created_at,
        "snapshot_expires_at": policy.snapshot_expires_at,
        "max_token_age_seconds": policy.max_token_age_seconds,
        "clock_uncertainty_seconds": u,
    }


def verify_operator_access(
    token: str, policy: OperatorAccessPolicy, *, purpose: Purpose, now: int,
) -> OperatorAccessEvidence:
    """Verify a v2 delegated API token under exact proposed subject/client pins.

    No token acquisition, JWKS lookup, service listener or authority state write
    occurs. A protected host must authenticate policy/keys/clock and separately
    enforce sessions, GitHub mapping and transaction-bound WebAuthn confirmation.
    """
    snapshot = _policy(policy, now)
    _check(type(purpose) is str and purpose in _PURPOSES, "operator_invalid_policy")
    _check(type(token) is str and 1 <= len(token) <= 32768, "operator_invalid_token")
    segments = token.split(".")
    _check(len(segments) == 3, "operator_invalid_token")
    header = _json(_decode(segments[0], 1024))
    raw = _decode(segments[1], 16384)
    signature = _decode(segments[2], 512)
    _check(set(header) <= {"alg", "kid", "typ", "x5t"} and {"alg", "kid", "typ"} <= set(header), "operator_pin_denied")
    _check(header["alg"] == "RS256" and header["typ"] == "JWT" and type(header["kid"]) is str, "operator_pin_denied")
    if "x5t" in header:
        _check(type(header["x5t"]) is str and len(_decode(header["x5t"], 20)) == 20, "operator_pin_denied")
    pin = next((key for key in policy.signing_keys if key.kid == header["kid"]), None)
    _check(pin is not None, "operator_pin_denied")
    try:
        _check(version("PyJWT") == "2.15.1" and version("cryptography") == "50.0.2", "operator_dependency_missing")
    except PackageNotFoundError:
        raise OperatorAccessDenied("operator_dependency_missing") from None
    import jwt
    from cryptography.exceptions import UnsupportedAlgorithm
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric import rsa
    try:
        key = serialization.load_der_public_key(pin.spki)
        _check(isinstance(key, rsa.RSAPublicKey) and 2048 <= key.key_size <= 4096, "operator_pin_denied")
        _check(key.public_bytes(serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo) == pin.spki, "operator_pin_denied")
        _check(len(signature) == key.key_size // 8, "operator_signature_denied")
        _check(jwt.PyJWS().decode(token, key=key, algorithms=["RS256"], options={"verify_signature": True}) == raw, "operator_signature_denied")
    except OperatorAccessDenied:
        raise
    except (jwt.PyJWTError, ValueError, TypeError, UnsupportedAlgorithm):
        raise OperatorAccessDenied("operator_signature_denied") from None
    claims = _json(raw)
    required = {"ver", "iss", "aud", "tid", "oid", "azp", "sub", "scp", "iat", "nbf", "exp"}
    _check(required <= set(claims), "operator_claim_denied")
    _check(claims["ver"] == "2.0" and claims["iss"] == f"https://login.microsoftonline.com/{policy.tenant_id}/v2.0", "operator_claim_denied")
    _check(claims["aud"] == policy.api_client_id and claims["tid"] == policy.tenant_id, "operator_claim_denied")
    _check(claims["azp"] == policy.browser_client_id and _guid(claims["oid"]) and claims["oid"] in policy.allowed_object_ids, "operator_claim_denied")
    _check(type(claims["sub"]) is str and 1 <= len(claims["sub"]) <= 256, "operator_claim_denied")
    _check("idtyp" not in claims or claims["idtyp"] == "user", "operator_claim_denied")
    scopes = claims["scp"]
    _check(type(scopes) is str and 1 <= len(scopes) <= 2048 and re.fullmatch(r"[A-Za-z][A-Za-z0-9_.-]*(?: [A-Za-z][A-Za-z0-9_.-]*)*", scopes) is not None, "operator_claim_denied")
    granted = scopes.split(" ")
    _check(len(granted) == len(set(granted)), "operator_claim_denied")
    required_scope = policy.purpose_scopes[_PURPOSES.index(purpose)]
    _check(required_scope in granted, "operator_claim_denied")
    for name in ("iat", "nbf", "exp"):
        _check(type(claims[name]) is int and 0 <= claims[name] < 2**63, "operator_claim_denied")
    u = policy.clock_uncertainty_seconds
    limit = min(claims["exp"], claims["iat"] + policy.max_token_age_seconds, policy.snapshot_expires_at)
    _check(max(claims["iat"], claims["nbf"]) <= now - u and now + u < limit, "operator_expired")
    return OperatorAccessEvidence(
        _digest(_canonical(snapshot)), _digest(token.encode()),
        _digest(_canonical(["FDO/operator-principal/v1", claims["tid"], claims["oid"]])),
        purpose, required_scope, now, limit - u,
    )
