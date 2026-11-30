"""Read-only delegated operator-token verification, never execution authority."""

from ._verifier import (
    OperatorAccessDenied, OperatorAccessEvidence, OperatorAccessPolicy,
    OperatorSigningKey, verify_operator_access,
)

__all__ = [
    "OperatorAccessDenied", "OperatorAccessEvidence", "OperatorAccessPolicy",
    "OperatorSigningKey", "verify_operator_access",
]
