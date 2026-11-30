"""Pinned-library verification of one unattested creation plus fresh confirmation.

Returns read-only evidence. No enrollment statement, root pin, signer, store,
counter bootstrap, grant or network operation exists here.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from importlib.metadata import version
import sys

from fabric_delivery_core.authorization import _canonical, sha256_digest

from ._ceremony import (
    MAX_CLOCK_UNCERTAINTY_SECONDS, EnrollmentCeremony, EnrollmentDenied, _b64,
    _require, ceremony_digest, creation_challenge, parse_confirmation, parse_creation,
)


# Same exact pins as the existing optional ``authority`` extra; duplicated to
# avoid coupling to that separately evolving package.
_PINS = {
    "webauthn": "3.0.1", "PyJWT": "2.15.1", "cryptography": "50.0.2",
    "cbor2": "6.3.0", "pyOpenSSL": "26.4.0", "pyasn1": "0.6.5",
    "pyasn1-modules": "0.4.2", "cffi": "2.1.1", "pycparser": "3.12",
}
CONFIRMATION_COUNTER_LOWER_BOUND = 0
PROVEN = (
    "confirmation_signature_verified_with_created_credential_key",
    "confirmation_challenge_bound_to_exact_creation_response_and_ceremony",
    "confirmation_signed_rp_id_hash_and_client_origin_matched",
    "confirmation_signed_flags_up_uv_single_device_not_backed_up",
    "confirmation_signed_counter_above_lower_bound_zero",
)
UNKNOWN = (
    "creation_authenticator_data_unattested",
    "creation_sign_count_untrusted_not_initial_counter",
    "hardware_model_key_custody_and_isolation_unknown",
    "up_uv_are_protocol_flags_not_person_custody",
    "human_identity_assignment_and_session_authenticity_unknown",
    "native_click_origin_and_browser_honesty_unproven",
    "credential_uniqueness_and_store_counter_bootstrap_unproven",
    "enrollment_statement_root_pin_and_root_custody_not_produced",
    "ceremony_configuration_clock_and_nonce_freshness_external",
)


@dataclass(frozen=True)
class EnrollmentProofEvidence:
    """Nonsecret read-only evidence; construction is not authentication.

    ``verified_confirmation_sign_count`` is candidate evidence for a later
    reviewed store gate, never an automatic initial or current counter.
    """

    profile: str
    ceremony_digest: str
    creation_response_digest: str
    confirmation_response_digest: str
    rp_id: str
    origin: str
    installation_id: str
    solution_id: str
    assignment_id: str
    assigned_human_id: int
    session_id: str
    user_handle: str
    credential_id: str
    credential_public_key_cose: str
    credential_public_key_spki_digest: str
    attestation_format: str
    unattested_aaguid: str
    unattested_creation_sign_count: int
    confirmation_counter_lower_bound: int
    verified_confirmation_sign_count: int
    verified_at: int
    clock_uncertainty_seconds: int
    ceremony_expires_at: int

    @property
    def proven(self) -> tuple[str, ...]:
        return PROVEN

    @property
    def unknown(self) -> tuple[str, ...]:
        return UNKNOWN

    @property
    def execution_enabled(self) -> bool:
        return False

    def to_json(self) -> str:
        return _canonical({
            **asdict(self), "schema_version": 1, "evidence_only": True,
            "execution_enabled": False, "enrollment_statement": False,
            "proven": list(PROVEN), "unknown": list(UNKNOWN),
        })


def _libraries():
    try:
        pins = dict(_PINS)
        if sys.version_info < (3, 13):
            pins["typing_extensions"] = "4.15.0"
        if any(version(name) != expected for name, expected in pins.items()):
            raise ValueError("dependency pin")
        from cryptography.hazmat.primitives import serialization
        from cryptography.hazmat.primitives.asymmetric import ec
        from webauthn import verify_authentication_response, verify_registration_response
        from webauthn.helpers import decode_credential_public_key, decoded_public_key_to_cryptography
        from webauthn.helpers.cose import COSEAlgorithmIdentifier
        from webauthn.helpers.structs import AttestationFormat, CredentialDeviceType
    except Exception:
        raise EnrollmentDenied("enrollment_dependency_unavailable") from None
    return (
        serialization, ec, verify_registration_response, verify_authentication_response,
        decode_credential_public_key, decoded_public_key_to_cryptography,
        COSEAlgorithmIdentifier, AttestationFormat, CredentialDeviceType,
    )


def _clock(ceremony: EnrollmentCeremony, now: object, uncertainty: object) -> None:
    _require("enrollment_invalid_ceremony", type(now) is int and 0 <= now <= 2**53)
    _require("enrollment_invalid_ceremony", type(uncertainty) is int and 0 <= uncertainty <= MAX_CLOCK_UNCERTAINTY_SECONDS)
    _require("enrollment_expired", ceremony.issued_at <= now + uncertainty)
    _require("enrollment_expired", now + uncertainty < ceremony.expires_at)


def _verify(ceremony, creation_response, confirmation_response, now, uncertainty) -> EnrollmentProofEvidence:
    digest = ceremony_digest(ceremony)
    _clock(ceremony, now, uncertainty)
    creation = parse_creation(ceremony, creation_response)
    confirmation, confirm_challenge = parse_confirmation(ceremony, creation, confirmation_response)
    (
        serialization, ec, verify_registration, verify_authentication, decode_key,
        to_cryptography, algorithms, formats, device_types,
    ) = _libraries()
    credential_id = _b64(creation.credential_id)
    try:
        registered = verify_registration(
            credential={
                "id": credential_id, "rawId": credential_id, "type": "public-key",
                "response": {
                    "clientDataJSON": _b64(creation.client_data),
                    "attestationObject": _b64(creation.attestation_object),
                },
                "clientExtensionResults": {},
            },
            expected_challenge=creation_challenge(ceremony), expected_rp_id=ceremony.rp_id,
            expected_origin=ceremony.origin, require_user_presence=True,
            require_user_verification=True,
            supported_pub_key_algs=[algorithms.ECDSA_SHA_256], pem_root_certs_bytes_by_fmt=None,
        )
        key = to_cryptography(decode_key(creation.cose_key))
        if (
            registered.fmt != formats.NONE or registered.credential_id != creation.credential_id
            or registered.credential_public_key != creation.cose_key
            or registered.sign_count != creation.sign_count or registered.user_verified is not True
            or registered.credential_device_type != device_types.SINGLE_DEVICE
            or registered.credential_backed_up is not False
            or not isinstance(key, ec.EllipticCurvePublicKey) or not isinstance(key.curve, ec.SECP256R1)
        ):
            raise ValueError("creation profile")
        spki = key.public_bytes(serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo)
    except Exception:
        raise EnrollmentDenied("enrollment_creation_denied") from None
    try:
        # Lower bound 0 is only valid because this credential was just created by
        # this ceremony; it asserts nothing about any store's counter state.
        confirmed = verify_authentication(
            credential={
                "id": credential_id, "rawId": credential_id, "type": "public-key",
                "response": {
                    "clientDataJSON": _b64(confirmation.client_data),
                    "authenticatorData": _b64(confirmation.authenticator_data),
                    "signature": _b64(confirmation.signature),
                    "userHandle": _b64(ceremony.user_handle),
                },
                "clientExtensionResults": {},
            },
            expected_challenge=confirm_challenge, expected_rp_id=ceremony.rp_id,
            expected_origin=ceremony.origin, credential_public_key=creation.cose_key,
            credential_current_sign_count=CONFIRMATION_COUNTER_LOWER_BOUND,
            require_user_verification=True,
        )
        if (
            confirmed.credential_id != creation.credential_id
            or confirmed.new_sign_count != confirmation.sign_count
            or confirmed.user_verified is not True
            or confirmed.credential_device_type != device_types.SINGLE_DEVICE
            or confirmed.credential_backed_up is not False
        ):
            raise ValueError("confirmation profile")
    except Exception:
        raise EnrollmentDenied("enrollment_confirmation_denied") from None
    # Strict hardware-counter profile: counterless (0) is unsupported, and the
    # unattested creation counter may only cause denial, never trust.
    _require("enrollment_counter_denied", confirmed.new_sign_count > CONFIRMATION_COUNTER_LOWER_BOUND)
    _require("enrollment_counter_denied", confirmed.new_sign_count > creation.sign_count)
    return EnrollmentProofEvidence(
        profile=ceremony.profile, ceremony_digest=digest,
        creation_response_digest=creation.raw_digest,
        confirmation_response_digest=confirmation.raw_digest,
        rp_id=ceremony.rp_id, origin=ceremony.origin,
        installation_id=ceremony.installation_id, solution_id=ceremony.solution_id,
        assignment_id=ceremony.assignment_id, assigned_human_id=ceremony.assigned_human_id,
        session_id=ceremony.session_id, user_handle=_b64(ceremony.user_handle),
        credential_id=credential_id, credential_public_key_cose=_b64(creation.cose_key),
        credential_public_key_spki_digest=sha256_digest(spki), attestation_format="none",
        unattested_aaguid=creation.aaguid.hex(),
        unattested_creation_sign_count=creation.sign_count,
        confirmation_counter_lower_bound=CONFIRMATION_COUNTER_LOWER_BOUND,
        verified_confirmation_sign_count=confirmed.new_sign_count,
        verified_at=now, clock_uncertainty_seconds=uncertainty,
        ceremony_expires_at=ceremony.expires_at,
    )


def verify_enrollment_proof(
    ceremony: EnrollmentCeremony, creation_response: bytes, confirmation_response: bytes,
    *, now: int, clock_uncertainty_seconds: int,
) -> EnrollmentProofEvidence:
    """Verify one unattested creation and its fresh signed confirmation.

    Parameters
    ----------
    ceremony : EnrollmentCeremony
        Exact operator-reviewed configuration (assertions, not authenticated).
    creation_response, confirmation_response : bytes
        Exact raw bounded JSON of ``webauthn.create`` and ``webauthn.get``.
    now, clock_uncertainty_seconds : int
        Caller-supplied clock and bounded uncertainty; not authenticated time.

    Returns
    -------
    EnrollmentProofEvidence
        Read-only evidence with explicit proven and unknown boundaries.

    Raises
    ------
    EnrollmentDenied
        Closed sanitized denial for any bound, binding, profile, signature,
        counter, clock or dependency failure.
    """
    try:
        return _verify(ceremony, creation_response, confirmation_response, now, clock_uncertainty_seconds)
    except EnrollmentDenied as denied:
        raise EnrollmentDenied(denied.reason) from None
    except Exception:
        raise EnrollmentDenied("enrollment_invalid_response") from None
