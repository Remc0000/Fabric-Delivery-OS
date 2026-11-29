"""Optional read-only enrollment registration + confirmation verifier.

Base import is standard-library-only; verification loads the pinned optional
``authority`` extra (WebAuthn/cryptography/cbor2) on explicit use. Not imported
by core, authority, state, control or CLIs. Never an enrollment statement,
root pin, signer, store, grant or counter bootstrap.
"""

from ._ceremony import (
    ENROLLMENT_PURPOSE, SUPPORTED_PROFILE, EnrollmentCeremony, EnrollmentDenied,
    confirmation_challenge, creation_challenge,
)
from ._verifier import EnrollmentProofEvidence, verify_enrollment_proof

__all__ = [
    "ENROLLMENT_PURPOSE", "SUPPORTED_PROFILE", "EnrollmentCeremony", "EnrollmentDenied",
    "EnrollmentProofEvidence", "confirmation_challenge", "creation_challenge",
    "verify_enrollment_proof",
]
