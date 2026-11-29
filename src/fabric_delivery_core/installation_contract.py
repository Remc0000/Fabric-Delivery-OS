"""Inert declared human assignments; no authentication, grants or installation."""

from __future__ import annotations

from dataclasses import asdict, dataclass, fields
import json

from .authorization import _canonical, _digest, _text, sha256_digest
from .preflight import _invalid_constant, _unique
from .request_registry import _positive


__all__ = [
    "HUMAN_ROLES", "DeclaredHuman", "HumanRoleAssignment", "RoleSeparation",
    "InstallationRolePolicy", "InstallationContract", "InstallationRoleReport",
    "InstallationContractDenied", "validate_installation_contract",
]

HUMAN_ROLES = (
    "specification_build_approver",
    "implementation_reviewer",
    "development_deployment_approver",
    "test_deployment_approver",
    "acceptant",
    "production_deployment_approver",
    "installation_administrator",
)
_MAX_JSON_BYTES = 64 * 1024
_REASONS = frozenset({
    "installation_invalid_record", "installation_invalid_json",
    "installation_unsupported_schema", "installation_size_limit",
    "installation_unknown_role", "installation_nonhuman_principal",
    "installation_incomplete_assignments", "installation_duplicate_role",
    "installation_invalid_separation", "installation_policy_mismatch",
    "installation_separation_conflict",
})


class InstallationContractDenied(Exception):
    """Closed denial reason; diagnostics never include supplied identifiers."""

    def __init__(self, reason: str) -> None:
        self.reason = (
            reason if type(reason) is str and reason in _REASONS
            else "installation_invalid_record"
        )
        super().__init__(self.reason)


def _string(value: object) -> None:
    if type(value) is not str:
        raise ValueError("invalid string")
    _text(value, "field")
    value.encode("utf-8")


def _role(value: object) -> None:
    if type(value) is not str or value not in HUMAN_ROLES:
        raise InstallationContractDenied("installation_unknown_role") from None


def _record(value: object, record_type: type) -> None:
    if type(value) is not record_type:
        raise ValueError("invalid record type")
    record_type.__post_init__(value)


def _records(value: object, record_type: type, maximum: int) -> None:
    if type(value) is not tuple or len(value) > maximum:
        raise ValueError("invalid tuple")
    for item in value:
        _record(item, record_type)


def _object(value: object, record_type: type) -> dict:
    if type(value) is not dict or set(value) != {f.name for f in fields(record_type)}:
        raise ValueError("record keys must match exactly")
    return value.copy()


def _array(value: object) -> list:
    if type(value) is not list:
        raise ValueError("JSON array required")
    return value


class _Record:
    __slots__ = ()

    def __repr__(self) -> str:
        return f"{type(self).__name__}(<private>)"

    def __post_init__(self) -> None:
        if hasattr(self, "schema_version") and (
            type(self.schema_version) is not int or self.schema_version != 1
        ):
            raise InstallationContractDenied("installation_unsupported_schema") from None
        try:
            self._validate()
            self.to_json()
        except (ValueError, TypeError, OverflowError, RecursionError, AttributeError):
            raise InstallationContractDenied("installation_invalid_record") from None

    def to_json(self) -> str:
        """Serialize private declarations in the core's canonical ASCII JSON form."""
        try:
            text = _canonical(asdict(self))
            size = len(text.encode("utf-8"))
        except (ValueError, TypeError, OverflowError, RecursionError, AttributeError):
            raise InstallationContractDenied("installation_invalid_record") from None
        if size > _MAX_JSON_BYTES:
            raise InstallationContractDenied("installation_size_limit") from None
        return text

    @classmethod
    def from_json(cls, text: str):
        """Parse bounded exact records; reject duplicate/missing/unknown fields."""
        if type(text) is not str:
            raise InstallationContractDenied("installation_invalid_json") from None
        try:
            size = len(text.encode("utf-8"))
        except UnicodeError:
            raise InstallationContractDenied("installation_invalid_json") from None
        if size > _MAX_JSON_BYTES:
            raise InstallationContractDenied("installation_size_limit") from None
        try:
            data = json.loads(
                text, object_pairs_hook=_unique, parse_constant=_invalid_constant,
            )
            return _from_data(cls, data)
        except (ValueError, TypeError, OverflowError, RecursionError, AttributeError):
            raise InstallationContractDenied("installation_invalid_json") from None

    @property
    def digest(self) -> str:
        """Bind declared bytes, not authenticated identity or effective policy."""
        return sha256_digest(self.to_json().encode("utf-8"))


@dataclass(frozen=True, repr=False, slots=True)
class DeclaredHuman(_Record):
    """The literal kind 'human' is a caller assertion, never credential proof."""

    kind: str
    github_user_id: int

    def _validate(self) -> None:
        if type(self.kind) is not str or self.kind != "human":
            raise InstallationContractDenied("installation_nonhuman_principal") from None
        _positive(self.github_user_id)


@dataclass(frozen=True, repr=False, slots=True)
class HumanRoleAssignment(_Record):
    role_id: str
    human: DeclaredHuman

    def _validate(self) -> None:
        _role(self.role_id)
        _record(self.human, DeclaredHuman)


@dataclass(frozen=True, repr=False, slots=True)
class RoleSeparation(_Record):
    first_role: str
    second_role: str

    def _validate(self) -> None:
        _role(self.first_role)
        _role(self.second_role)
        if self.first_role == self.second_role:
            raise InstallationContractDenied("installation_invalid_separation") from None


@dataclass(frozen=True, repr=False, slots=True)
class InstallationRolePolicy(_Record):
    """Explicit private policy; solo shares roles, separated checks listed pairs."""

    installation_id: str
    version: str
    profile: str
    required_separations: tuple[RoleSeparation, ...]
    schema_version: int

    def _validate(self) -> None:
        _string(self.installation_id)
        _string(self.version)
        if type(self.profile) is not str or self.profile not in ("solo", "separated"):
            raise ValueError("unknown profile")
        _records(self.required_separations, RoleSeparation, 21)
        pairs = [
            frozenset((pair.first_role, pair.second_role))
            for pair in self.required_separations
        ]
        if (
            len(set(pairs)) != len(pairs)
            or (self.profile == "solo" and pairs)
            or (self.profile == "separated" and not pairs)
        ):
            raise InstallationContractDenied("installation_invalid_separation") from None


@dataclass(frozen=True, repr=False, slots=True)
class InstallationContract(_Record):
    """Complete declared role sub-contract, not the full bootstrap configuration."""

    installation_id: str
    policy: InstallationRolePolicy
    assignments: tuple[HumanRoleAssignment, ...]
    schema_version: int

    def _validate(self) -> None:
        _string(self.installation_id)
        _record(self.policy, InstallationRolePolicy)
        if self.installation_id != self.policy.installation_id:
            raise InstallationContractDenied("installation_policy_mismatch") from None
        _records(self.assignments, HumanRoleAssignment, 7)
        roles = [assignment.role_id for assignment in self.assignments]
        if len(set(roles)) != len(roles):
            raise InstallationContractDenied("installation_duplicate_role") from None
        if set(roles) != set(HUMAN_ROLES):
            raise InstallationContractDenied("installation_incomplete_assignments") from None


@dataclass(frozen=True, repr=False, slots=True)
class InstallationRoleReport:
    """Local consistency observation only; possession is not validation proof."""

    contract_digest: str

    def __post_init__(self) -> None:
        try:
            if type(self.contract_digest) is not str:
                raise ValueError("invalid digest")
            _digest(self.contract_digest, "contract_digest")
        except (ValueError, TypeError):
            raise InstallationContractDenied("installation_invalid_record") from None

    def __repr__(self) -> str:
        return "InstallationRoleReport(<private>)"

    @property
    def execution_enabled(self) -> bool:
        return False

    @property
    def authentication(self) -> str:
        return "unknown"

    def to_json(self) -> str:
        """Report declared consistency without identities or readiness claims."""
        return _canonical({
            "schema_version": 1,
            "scope": "offline_only",
            "status": "declared_valid",
            "contract_digest": self.contract_digest,
            "execution_enabled": self.execution_enabled,
            "authentication": self.authentication,
            "live_execution": "unsupported",
        })


def _from_data(record_type: type, value: object):
    data = _object(value, record_type)
    if record_type is HumanRoleAssignment:
        data["human"] = _from_data(DeclaredHuman, data["human"])
    elif record_type is InstallationRolePolicy:
        data["required_separations"] = tuple(
            _from_data(RoleSeparation, pair)
            for pair in _array(data["required_separations"])
        )
    elif record_type is InstallationContract:
        data["policy"] = _from_data(InstallationRolePolicy, data["policy"])
        data["assignments"] = tuple(
            _from_data(HumanRoleAssignment, assignment)
            for assignment in _array(data["assignments"])
        )
    return record_type(**data)


def validate_installation_contract(
    contract: InstallationContract,
) -> InstallationRoleReport:
    """Check complete declarations and explicitly required different-human pairs.

    Raises
    ------
    InstallationContractDenied
        On malformed records, policy mismatch or a declared separation conflict.
        No authentication, authority, live readiness or file/network effects follow.
    """
    try:
        _record(contract, InstallationContract)
    except (ValueError, TypeError, OverflowError, RecursionError, AttributeError):
        raise InstallationContractDenied("installation_invalid_record") from None
    identities = {
        assignment.role_id: assignment.human.github_user_id
        for assignment in contract.assignments
    }
    for pair in contract.policy.required_separations:
        if identities[pair.first_role] == identities[pair.second_role]:
            raise InstallationContractDenied("installation_separation_conflict") from None
    return InstallationRoleReport(contract.digest)
