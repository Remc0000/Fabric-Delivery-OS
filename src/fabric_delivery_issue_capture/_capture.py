"""Bounded double-read observation using the existing fixed-origin GET client."""

from __future__ import annotations

from dataclasses import asdict, dataclass
import re
import time
from typing import Callable, TYPE_CHECKING

from fabric_delivery_core.authorization import AuthorizationDenied, _canonical, sha256_digest
from fabric_delivery_core.github_intake import GitHubIntakeDenied, GitHubIssueSnapshot

if TYPE_CHECKING:
    from fabric_delivery_core.github_approval import GitHubReadClient


_REASONS = frozenset({
    "capture_target_denied", "capture_client_denied", "capture_dependency_unavailable",
    "capture_transport_denied", "capture_repository_denied", "capture_issue_denied",
    "capture_drift_denied", "capture_window_denied", "capture_size_denied",
})


class IssueCaptureDenied(ValueError):
    """Closed denial, never a token, private route, body or remote traceback."""

    def __init__(self, reason: str):
        self.reason = reason if reason in _REASONS else "capture_issue_denied"
        super().__init__(self.reason)


def _check(value: bool, reason: str) -> None:
    if not value:
        raise IssueCaptureDenied(reason)


def _id(value: object) -> bool:
    return type(value) is int and 0 < value < 2**63


def _now() -> int:
    return time.time_ns() // 1_000_000_000


@dataclass(frozen=True, repr=False)
class IssueCaptureTarget:
    """Explicit proposed private route, not authenticated App/access policy."""

    owner: str
    owner_id: int
    repository: str
    repository_id: int
    max_capture_seconds: int
    max_snapshot_bytes: int

    def __post_init__(self):
        _check(type(self.owner) is str and re.fullmatch(
            r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?", self.owner,
        ) is not None, "capture_target_denied")
        _check(type(self.repository) is str and re.fullmatch(
            r"[A-Za-z0-9][A-Za-z0-9_.-]{0,99}", self.repository,
        ) is not None, "capture_target_denied")
        _check(_id(self.owner_id) and _id(self.repository_id), "capture_target_denied")
        _check(type(self.max_capture_seconds) is int and 1 <= self.max_capture_seconds <= 120, "capture_target_denied")
        _check(type(self.max_snapshot_bytes) is int and 512 <= self.max_snapshot_bytes <= 65536, "capture_target_denied")


@dataclass(frozen=True, repr=False)
class CapturedIssue:
    """Private normalized data and inert receipt; construction is not proof."""

    snapshot: GitHubIssueSnapshot
    target_digest: str
    started_at: int
    observed_at: int

    @property
    def execution_enabled(self) -> bool:
        return False

    def to_json(self) -> str:
        """Digest-only receipt; private snapshot must stay with its operator."""
        return _canonical({
            "schema_version": 1, "snapshot_digest": self.snapshot.digest,
            "target_digest": self.target_digest, "started_at": self.started_at,
            "observed_at": self.observed_at, "execution_enabled": False,
            "human_scope_verified": False, "registry_updated": False,
            "unknown": [
                "token_provider_app_and_installation_provenance",
                "policy_clock_and_host_integrity", "human_identity_and_first_scope",
                "atomic_or_historical_issue_consistency", "live_admission_and_grants",
            ],
        })


def _window(started: int, target: IssueCaptureTarget) -> int:
    now = _now()
    _check(type(now) is int and 0 <= now < 2**63, "capture_window_denied")
    _check(started <= now < started + target.max_capture_seconds, "capture_window_denied")
    return now


def _repository(raw: object, target: IssueCaptureTarget) -> None:
    _check(type(raw) is dict, "capture_repository_denied")
    owner = raw.get("owner")
    _check(type(owner) is dict, "capture_repository_denied")
    _check(_id(raw.get("id")) and raw["id"] == target.repository_id, "capture_repository_denied")
    _check(raw.get("private") is True and raw.get("name") == target.repository, "capture_repository_denied")
    _check(raw.get("full_name") == target.owner + "/" + target.repository, "capture_repository_denied")
    _check(_id(owner.get("id")) and owner["id"] == target.owner_id and owner.get("login") == target.owner, "capture_repository_denied")


def _issue(raw: object, target: IssueCaptureTarget, number: int, observed: int, parse_date: Callable[[object], int]) -> tuple[int, GitHubIssueSnapshot]:
    _check(type(raw) is dict, "capture_issue_denied")
    _check("pull_request" not in raw and raw.get("state") == "open", "capture_issue_denied")
    route = "https://api.github.com/repos/" + target.owner + "/" + target.repository
    _check(raw.get("repository_url") == route and raw.get("url") == route + "/issues/" + str(number), "capture_issue_denied")
    _check(_id(raw.get("id")) and _id(raw.get("number")) and raw["number"] == number, "capture_issue_denied")
    user = raw.get("user")
    _check(type(user) is dict and _id(user.get("id")), "capture_issue_denied")
    _check({"title", "body", "updated_at"} <= set(raw), "capture_issue_denied")
    try:
        updated = parse_date(raw["updated_at"])
    except AuthorizationDenied:
        raise IssueCaptureDenied("capture_issue_denied") from None
    _check(type(updated) is int and 0 <= updated <= observed, "capture_window_denied")
    snapshot = GitHubIssueSnapshot(
        target.repository_id, True, number, raw["title"], raw["body"],
        user["id"], user.get("type"), updated,
    )
    _check(len(snapshot.to_json().encode("utf-8")) <= target.max_snapshot_bytes, "capture_size_denied")
    return raw["id"], snapshot


def capture_issue(
    client: GitHubReadClient, target: IssueCaptureTarget, issue_number: int,
) -> CapturedIssue:
    """Observe one explicit private open issue without intake/state/authority.

    At most four existing GET-client calls: repository, issue twice, repository.
    Double reads detect selected-field drift, not historical/atomic consistency.
    Credentials/pins/access and first substantive human scope remain external.
    """
    _check(type(target) is IssueCaptureTarget and _id(issue_number), "capture_target_denied")
    try:
        from fabric_delivery_core.github_approval import GitHubReadClient, _date
    except ModuleNotFoundError:
        raise IssueCaptureDenied("capture_dependency_unavailable") from None
    _check(type(client) is GitHubReadClient, "capture_client_denied")
    started = _now()
    _check(type(started) is int and 0 <= started < 2**63, "capture_window_denied")
    route = "/repos/" + target.owner + "/" + target.repository
    try:
        _window(started, target)
        _repository(client.get(route), target)
        _window(started, target)
        first_raw = client.get(route + "/issues/" + str(issue_number))
        first = _issue(first_raw, target, issue_number, _window(started, target), _date)
        _window(started, target)
        second_raw = client.get(route + "/issues/" + str(issue_number))
        second = _issue(second_raw, target, issue_number, _window(started, target), _date)
        _check(first[0] == second[0] and first[1].to_json() == second[1].to_json(), "capture_drift_denied")
        _window(started, target)
        _repository(client.get(route), target)
        observed = _window(started, target)
    except AuthorizationDenied:
        raise IssueCaptureDenied("capture_transport_denied") from None
    except GitHubIntakeDenied:
        raise IssueCaptureDenied("capture_issue_denied") from None
    return CapturedIssue(
        first[1], sha256_digest(_canonical(asdict(target)).encode()), started, observed,
    )
