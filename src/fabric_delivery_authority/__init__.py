"""Optional read-only external evidence boundary; never an execution issuer.

Base import is standard-library-only. Verification loads the pinned optional
crypto extra on explicit use. The core, CLIs and model do not import this package.
"""

from ._records import AuthorityDenied, AuthorityRecord, parse_record
from ._verifier import (
    AuthorityContext, AuthorityEvidence, AuthorityKeyPin, AuthorityVerificationBundle,
    ScopeVerificationBundle, verify_authority, verify_enrollment, verify_fresh_scope,
    verify_policy, verify_scope,
)

__all__ = [
    "AuthorityContext", "AuthorityDenied", "AuthorityEvidence", "AuthorityKeyPin",
    "AuthorityRecord", "AuthorityVerificationBundle", "ScopeVerificationBundle",
    "parse_record", "verify_authority", "verify_enrollment", "verify_fresh_scope",
    "verify_policy", "verify_scope",
]
