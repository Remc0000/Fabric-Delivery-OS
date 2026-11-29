"""Stdlib-only strict ceremony configuration, response grammar and challenges.

Nothing here verifies a signature or authenticates any caller value.
"""

from __future__ import annotations

import base64
from dataclasses import dataclass
import hashlib
import json
import re

from fabric_delivery_core.authorization import _canonical, sha256_digest


SUPPORTED_PROFILE = "fdo-enrollment-es256-uvup-single-device-unattested-v1"
HARDWARE_ATTESTED_PROFILE = "fdo-enrollment-es256-hardware-attested-v1"
ENROLLMENT_PURPOSE = "fdo-operator-credential-enrollment-v1"
_CREATION_DOMAIN = b"FDO/enrollment/creation/v1"
_CONFIRMATION_DOMAIN = b"FDO/enrollment/confirmation/v1"

REASONS = frozenset({
    "enrollment_invalid_ceremony", "enrollment_invalid_response",
    "enrollment_profile_unsupported", "enrollment_expired",
    "enrollment_binding_mismatch", "enrollment_creation_denied",
    "enrollment_confirmation_denied", "enrollment_counter_denied",
    "enrollment_dependency_unavailable",
})
MAX_CREATION_BYTES = 8192
MAX_CONFIRMATION_BYTES = 4096
MAX_CLIENT_DATA_BYTES = 1024
MAX_ATTESTATION_BYTES = 1024
MAX_LIFETIME_SECONDS = 600
MAX_CLOCK_UNCERTAINTY_SECONDS = 120

_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,127}")
_LABEL = r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?"
_RP_ID = re.compile(rf"(?=.{{1,253}}$){_LABEL}(?:\.{_LABEL})+")
_B64 = re.compile(r"[A-Za-z0-9_-]+")
# {"fmt": "none", "attStmt": {}, "authData": <bstr>} in canonical CBOR order.
_FMT_KEY = bytes.fromhex("a363666d74")
_ATTESTATION_PREFIX = _FMT_KEY + bytes.fromhex("646e6f6e656761747453746d74a0686175746844617461")
_COSE_PREFIX = bytes.fromhex("a5010203262001215820")
_COSE_Y = bytes.fromhex("225820")
_COSE_LENGTH = 77
_CREATION_FLAGS = 0x45  # UP | UV | AT; BE, BS and ED clear
_CONFIRMATION_FLAGS = 0x05  # UP | UV; BE, BS, AT and ED clear
_TOP_KEYS = frozenset({"id", "rawId", "type", "response", "clientExtensionResults"})
_CREATION_KEYS = frozenset({"clientDataJSON", "attestationObject"})
_CONFIRMATION_KEYS = frozenset({"clientDataJSON", "authenticatorData", "signature", "userHandle"})
_CLIENT_DATA_KEYS = frozenset({"type", "challenge", "origin"})
# Chromium client_data_json.cc randomly adds this exact signed key/value; nothing else is tolerated.
_CHROMIUM_GREASE_KEY = "other_keys_can_be_added_here"
_CHROMIUM_GREASE_VALUE = "do not compare clientDataJSON against a template. See https://goo.gl/yabPex"
_CLIENT_DATA_OPTIONAL = frozenset({"crossOrigin", _CHROMIUM_GREASE_KEY})


class EnrollmentDenied(Exception):
    """Closed sanitized denial; never chains library errors or echoes input."""

    def __init__(self, reason: str) -> None:
        self.reason = reason if type(reason) is str and reason in REASONS else "enrollment_invalid_response"
        super().__init__(self.reason)


def _require(reason: str, condition: bool) -> None:
    if not condition:
        raise EnrollmentDenied(reason)


@dataclass(frozen=True)
class EnrollmentCeremony:
    """Exact operator-reviewed ceremony inputs; assertions, not authenticated facts.

    No loader or default exists. Nonces must be fresh 32-byte random values the
    operator generated for this single ceremony; this type cannot prove that.
    """

    profile: str
    purpose: str
    rp_id: str
    origin: str
    installation_id: str
    solution_id: str
    assignment_id: str
    assigned_human_id: int
    session_id: str
    user_handle: bytes
    issued_at: int
    expires_at: int
    creation_nonce: bytes
    confirmation_nonce: bytes


@dataclass(frozen=True)
class ParsedCreation:
    raw_digest: str
    client_data: bytes
    attestation_object: bytes
    credential_id: bytes
    cose_key: bytes
    sign_count: int
    aaguid: bytes


@dataclass(frozen=True)
class ParsedConfirmation:
    raw_digest: str
    client_data: bytes
    authenticator_data: bytes
    signature: bytes
    sign_count: int


def _b64(value: bytes) -> str:
    return base64.urlsafe_b64encode(value).decode("ascii").rstrip("=")


def _unb64(value: object, minimum: int, maximum: int) -> bytes:
    _require("enrollment_invalid_response", type(value) is str and _B64.fullmatch(value) is not None)
    _require("enrollment_invalid_response", len(value) <= (maximum * 4 + 2) // 3)
    try:
        raw = base64.b64decode(value + "=" * (-len(value) % 4), altchars=b"-_", validate=True)
    except Exception:
        raise EnrollmentDenied("enrollment_invalid_response") from None
    _require("enrollment_invalid_response", minimum <= len(raw) <= maximum and _b64(raw) == value)
    return raw


def _unique(pairs: list) -> dict:
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate key")
        result[key] = value
    return result


def _refuse_number(_: str) -> None:
    raise ValueError("number")


def _json(raw: object, maximum: int) -> dict:
    # No numbers of any kind occur in the accepted shapes; refusing them at parse
    # time also removes float/NaN/Infinity/huge-integer handling entirely.
    _require("enrollment_invalid_response", type(raw) is bytes and 1 <= len(raw) <= maximum)
    _require("enrollment_invalid_response", not raw.startswith(b"\xef\xbb\xbf"))
    try:
        value = json.loads(
            raw.decode("utf-8", errors="strict"), object_pairs_hook=_unique,
            parse_float=_refuse_number, parse_int=_refuse_number, parse_constant=_refuse_number,
        )
    except Exception:
        raise EnrollmentDenied("enrollment_invalid_response") from None
    _require("enrollment_invalid_response", type(value) is dict)
    return value


def _text(value: object, pattern: re.Pattern) -> bool:
    return type(value) is str and pattern.fullmatch(value) is not None


def _ceremony(c: EnrollmentCeremony) -> None:
    _require("enrollment_invalid_ceremony", type(c) is EnrollmentCeremony)
    _require("enrollment_profile_unsupported", type(c.profile) is str and c.profile == SUPPORTED_PROFILE)
    _require("enrollment_invalid_ceremony", type(c.purpose) is str and c.purpose == ENROLLMENT_PURPOSE)
    _require("enrollment_invalid_ceremony", _text(c.rp_id, _RP_ID) and type(c.origin) is str and c.origin == "https://" + c.rp_id)
    for value in (c.installation_id, c.solution_id, c.assignment_id, c.session_id):
        _require("enrollment_invalid_ceremony", _text(value, _ID))
    _require("enrollment_invalid_ceremony", type(c.assigned_human_id) is int and 1 <= c.assigned_human_id <= 2**63 - 1)
    _require("enrollment_invalid_ceremony", type(c.user_handle) is bytes and 1 <= len(c.user_handle) <= 64)
    for value in (c.issued_at, c.expires_at):
        _require("enrollment_invalid_ceremony", type(value) is int and 0 <= value <= 2**53)
    _require("enrollment_invalid_ceremony", 0 < c.expires_at - c.issued_at <= MAX_LIFETIME_SECONDS)
    for nonce in (c.creation_nonce, c.confirmation_nonce):
        _require("enrollment_invalid_ceremony", type(nonce) is bytes and len(nonce) == 32)
    _require("enrollment_invalid_ceremony", c.creation_nonce != c.confirmation_nonce)


def ceremony_digest(c: EnrollmentCeremony) -> str:
    _ceremony(c)
    return sha256_digest(_canonical({
        "schema_version": 1, "profile": c.profile, "purpose": c.purpose,
        "rp_id": c.rp_id, "origin": c.origin, "installation_id": c.installation_id,
        "solution_id": c.solution_id, "assignment_id": c.assignment_id,
        "assigned_human_id": c.assigned_human_id, "session_id": c.session_id,
        "user_handle": _b64(c.user_handle), "issued_at": c.issued_at, "expires_at": c.expires_at,
    }).encode("utf-8"))


def creation_challenge(ceremony: EnrollmentCeremony) -> bytes:
    """Return the 32-byte domain-separated creation challenge (stdlib only)."""
    digest = ceremony_digest(ceremony)
    return hashlib.sha256(
        _CREATION_DOMAIN + b"\0" + digest.encode("ascii") + b"\0" + ceremony.creation_nonce,
    ).digest()


def _client_data(raw: bytes, kind: str, challenge: bytes, origin: str) -> None:
    data = _json(raw, MAX_CLIENT_DATA_BYTES)
    _require("enrollment_invalid_response", _CLIENT_DATA_KEYS <= set(data) <= _CLIENT_DATA_KEYS | _CLIENT_DATA_OPTIONAL)
    _require("enrollment_invalid_response", all(type(data[k]) is str for k in _CLIENT_DATA_KEYS))
    _require("enrollment_invalid_response", data.get("crossOrigin", False) is False)
    grease = data.get(_CHROMIUM_GREASE_KEY, _CHROMIUM_GREASE_VALUE)
    _require("enrollment_invalid_response", type(grease) is str and grease == _CHROMIUM_GREASE_VALUE)
    _require("enrollment_binding_mismatch", data["type"] == kind)
    _require("enrollment_binding_mismatch", data["origin"] == origin)
    _require("enrollment_binding_mismatch", data["challenge"] == _b64(challenge))


def _envelope(value: dict, response_keys: frozenset) -> tuple[bytes, dict]:
    _require("enrollment_invalid_response", set(value) == _TOP_KEYS)
    _require("enrollment_invalid_response", value["type"] == "public-key")
    _require("enrollment_invalid_response", type(value["clientExtensionResults"]) is dict and not value["clientExtensionResults"])
    _require("enrollment_invalid_response", type(value["response"]) is dict and set(value["response"]) == response_keys)
    credential_id = _unb64(value["rawId"], 16, 255)
    _require("enrollment_invalid_response", value["id"] == value["rawId"])
    return credential_id, value["response"]


def _rp_hash(rp_id: str) -> bytes:
    return hashlib.sha256(rp_id.encode("ascii")).digest()


def parse_creation(ceremony: EnrollmentCeremony, raw: object) -> ParsedCreation:
    challenge = creation_challenge(ceremony)
    credential_id, response = _envelope(_json(raw, MAX_CREATION_BYTES), _CREATION_KEYS)
    client_data = _unb64(response["clientDataJSON"], 1, MAX_CLIENT_DATA_BYTES)
    _client_data(client_data, "webauthn.create", challenge, ceremony.origin)
    attestation = _unb64(response["attestationObject"], 1, MAX_ATTESTATION_BYTES)
    # Any attestation format other than "none" is an unsupported (never weakened)
    # profile; anything else outside the exact canonical map is malformed.
    _require("enrollment_invalid_response", attestation.startswith(_FMT_KEY))
    _require("enrollment_profile_unsupported", attestation[len(_FMT_KEY):len(_FMT_KEY) + 5] == b"\x64none")
    _require("enrollment_invalid_response", attestation.startswith(_ATTESTATION_PREFIX))
    rest = attestation[len(_ATTESTATION_PREFIX):]
    if rest[:1] == b"\x58" and len(rest) >= 2:
        length, auth, minimal = rest[1], rest[2:], rest[1] >= 24
    else:
        _require("enrollment_invalid_response", rest[:1] == b"\x59" and len(rest) >= 3)
        length, auth = int.from_bytes(rest[1:3], "big"), rest[3:]
        minimal = length >= 256
    _require("enrollment_invalid_response", minimal)
    _require("enrollment_invalid_response", len(auth) == length)
    _require("enrollment_invalid_response", len(auth) == 55 + len(credential_id) + _COSE_LENGTH)
    _require("enrollment_binding_mismatch", auth[:32] == _rp_hash(ceremony.rp_id))
    _require("enrollment_creation_denied", auth[32] == _CREATION_FLAGS)
    _require("enrollment_binding_mismatch", int.from_bytes(auth[53:55], "big") == len(credential_id))
    _require("enrollment_binding_mismatch", auth[55:55 + len(credential_id)] == credential_id)
    cose = auth[55 + len(credential_id):]
    _require("enrollment_invalid_response", cose[:10] == _COSE_PREFIX and cose[42:45] == _COSE_Y)
    return ParsedCreation(
        sha256_digest(raw), client_data, attestation, credential_id, cose,
        int.from_bytes(auth[33:37], "big"), auth[37:53],
    )


def _binding(ceremony: EnrollmentCeremony, creation: ParsedCreation) -> bytes:
    return hashlib.sha256(
        _CONFIRMATION_DOMAIN + b"\0" + _canonical({
            "ceremony_digest": ceremony_digest(ceremony),
            "creation_challenge": _b64(creation_challenge(ceremony)),
            "creation_response_digest": creation.raw_digest,
            "credential_id": _b64(creation.credential_id),
            "credential_public_key_cose": _b64(creation.cose_key),
        }).encode("utf-8") + b"\0" + ceremony.confirmation_nonce,
    ).digest()


def confirmation_challenge(ceremony: EnrollmentCeremony, creation_response: bytes) -> bytes:
    """Return the confirmation challenge bound to exact creation bytes.

    Performs only the stdlib structural parse of the creation response; this is
    not verification of either ceremony.
    """
    try:
        return _binding(ceremony, parse_creation(ceremony, creation_response))
    except EnrollmentDenied:
        raise
    except Exception:
        raise EnrollmentDenied("enrollment_invalid_response") from None


def parse_confirmation(ceremony: EnrollmentCeremony, creation: ParsedCreation, raw: object) -> tuple[ParsedConfirmation, bytes]:
    challenge = _binding(ceremony, creation)
    credential_id, response = _envelope(_json(raw, MAX_CONFIRMATION_BYTES), _CONFIRMATION_KEYS)
    _require("enrollment_binding_mismatch", credential_id == creation.credential_id)
    _require("enrollment_binding_mismatch", _unb64(response["userHandle"], 1, 64) == ceremony.user_handle)
    client_data = _unb64(response["clientDataJSON"], 1, MAX_CLIENT_DATA_BYTES)
    _client_data(client_data, "webauthn.get", challenge, ceremony.origin)
    auth = _unb64(response["authenticatorData"], 37, 37)
    _require("enrollment_binding_mismatch", auth[:32] == _rp_hash(ceremony.rp_id))
    _require("enrollment_confirmation_denied", auth[32] == _CONFIRMATION_FLAGS)
    signature = _unb64(response["signature"], 8, 72)
    _require("enrollment_invalid_response", signature[0] == 0x30)
    return ParsedConfirmation(
        sha256_digest(raw), client_data, auth, signature, int.from_bytes(auth[33:37], "big"),
    ), challenge
