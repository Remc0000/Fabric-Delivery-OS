"""Offline Teams intent adapter. No collection, transport, creation or authority."""

from __future__ import annotations

from dataclasses import asdict, dataclass, fields
import json
import re
from typing import TYPE_CHECKING

from fabric_delivery_core.authorization import _canonical, sha256_digest
from fabric_delivery_core.preflight import _invalid_constant, _unique

if TYPE_CHECKING:
    from fabric_delivery_core.github_intake import GitHubIssueSnapshot


__all__ = ["TeamsEnvelope", "TeamsRoute", "TeamsIssueDraft", "TeamsIntakeDenied",
           "prepare_issue_draft", "review_content_digest"]

MAX_ENVELOPE_BYTES = 16_384
_DENIALS = frozenset({
    "teams_invalid_input", "teams_invalid_json", "teams_input_too_large",
    "teams_unsupported_schema", "teams_content_denied", "teams_route_denied",
    "teams_audience_denied", "teams_correlation_conflict", "teams_capture_mismatch",
})
_OPAQUE = re.compile(r"[A-Za-z0-9_-]{1,128}", re.ASCII)
# Deliberately small plain-prose subset: no links, Markdown, HTML, mentions,
# path separators, code, newlines or hidden controls. Never strip forbidden text.
_PROSE = re.compile(r"[A-Za-z0-9 .,!?()'-]+", re.ASCII)
_REPOSITORY = re.compile(r"[A-Za-z0-9_-][A-Za-z0-9_.-]{0,99}", re.ASCII)
_SHA = re.compile(r"sha256:[0-9a-f]{64}", re.ASCII)


class TeamsIntakeDenied(Exception):
    """Closed diagnostic; no private text, route, identifiers or raw exception."""

    def __init__(self, reason: str) -> None:
        self.reason = reason if type(reason) is str and reason in _DENIALS else "teams_invalid_input"
        super().__init__(self.reason)


def _match(value: object, pattern: re.Pattern[str]) -> bool:
    return type(value) is str and pattern.fullmatch(value) is not None


def _schema(value: object) -> None:
    if type(value) is not int or value != 1:
        raise TeamsIntakeDenied("teams_unsupported_schema")


def _content(title: object, body: object) -> None:
    for text, limit in ((title, 160), (body, 2000)):
        if (
            not _match(text, _PROSE) or len(text) > limit
            or not text.strip() or text != text.strip()
        ):
            raise TeamsIntakeDenied("teams_content_denied")


def review_content_digest(title: str, body: str) -> str:
    """Bind exact minimal prose for separate operator review, not classify data.

    A matching digest does not establish source authority, safety or identity.
    """
    _content(title, body)
    return sha256_digest(_canonical({"title": title, "body": body}).encode("utf-8"))


@dataclass(frozen=True, repr=False)
class TeamsEnvelope:
    """Explicitly supplied minimal intent, NOT Graph/Bot Framework message JSON.

    All attribution, audience and classification values remain caller assertions.
    No source link, attachment, history, credentials or extra fields are accepted.
    """

    tenant_id: str
    channel_id: str
    thread_id: str
    message_id: str
    revision: str
    source_audience_id: str
    issue_audience_id: str
    title: str
    body: str
    content_kind: str
    schema_version: int = 1

    def __post_init__(self) -> None:
        _schema(self.schema_version)
        for name in (
            "tenant_id", "channel_id", "thread_id", "message_id", "revision",
            "source_audience_id", "issue_audience_id",
        ):
            if not _match(getattr(self, name), _OPAQUE):
                raise TeamsIntakeDenied("teams_invalid_input")
        if type(self.content_kind) is not str or self.content_kind != "minimal-intent":
            raise TeamsIntakeDenied("teams_content_denied")
        _content(self.title, self.body)

    def to_json(self) -> str:
        """Return PRIVATE canonical envelope; never a feedback projection."""
        return _canonical(asdict(self))

    @classmethod
    def from_json(cls, text: str) -> TeamsEnvelope:
        """Parse exact bounded schema, rejecting duplicates and unknown fields."""
        if type(text) is not str:
            raise TeamsIntakeDenied("teams_invalid_json")
        try:
            size = len(text.encode("utf-8"))
        except UnicodeEncodeError:
            raise TeamsIntakeDenied("teams_invalid_json") from None
        if size > MAX_ENVELOPE_BYTES:
            raise TeamsIntakeDenied("teams_input_too_large")
        try:
            data = json.loads(text, object_pairs_hook=_unique, parse_constant=_invalid_constant)
        except (ValueError, RecursionError):
            raise TeamsIntakeDenied("teams_invalid_json") from None
        if type(data) is not dict or set(data) != {item.name for item in fields(cls)}:
            raise TeamsIntakeDenied("teams_invalid_json")
        return cls(**data)

    @property
    def digest(self) -> str:
        """Bind all supplied fields, including revision and both audience pins."""
        return sha256_digest(self.to_json().encode("utf-8"))


@dataclass(frozen=True, repr=False)
class TeamsRoute:
    """Trusted-caller private configuration, not authenticated eligibility.

    The reviewed content digest must be supplied independently of the envelope.
    There are deliberately no auth-success flags or arbitrary destination URLs.
    """

    installation_id: str
    tenant_id: str
    channel_id: str
    source_audience_id: str
    issue_audience_id: str
    repository_id: int
    repository_owner: str
    repository_name: str
    repository_private: bool
    reviewed_content_digest: str
    schema_version: int = 1

    def __post_init__(self) -> None:
        _schema(self.schema_version)
        for name in (
            "installation_id", "tenant_id", "channel_id",
            "source_audience_id", "issue_audience_id",
        ):
            if not _match(getattr(self, name), _OPAQUE):
                raise TeamsIntakeDenied("teams_invalid_input")
        if (
            type(self.repository_id) is not int
            or not 1 <= self.repository_id <= 2**63 - 1
            or self.repository_private is not True
            or not _match(self.repository_owner, _OPAQUE)
            or not _match(self.repository_name, _REPOSITORY)
        ):
            raise TeamsIntakeDenied("teams_route_denied")
        if not _match(self.reviewed_content_digest, _SHA):
            raise TeamsIntakeDenied("teams_content_denied")

    @property
    def digest(self) -> str:
        """Bind every private configuration field, without proving its provenance."""
        return sha256_digest(_canonical(asdict(self)).encode("utf-8"))


@dataclass(frozen=True, repr=False)
class TeamsIssueDraft:
    """Private inert draft and correlation metadata, never a creation receipt.

    Retain the original externally for comparison; this object supplies no
    persistent deduplication, confirmed outcome, replay burn or live coordinator.
    """

    envelope: TeamsEnvelope
    route: TeamsRoute

    def __post_init__(self) -> None:
        if type(self.envelope) is not TeamsEnvelope or type(self.route) is not TeamsRoute:
            raise TeamsIntakeDenied("teams_invalid_input")
        source, route = self.envelope, self.route
        if (source.tenant_id, source.channel_id) != (route.tenant_id, route.channel_id):
            raise TeamsIntakeDenied("teams_route_denied")
        if (
            source.source_audience_id != route.source_audience_id
            or source.issue_audience_id != route.issue_audience_id
        ):
            raise TeamsIntakeDenied("teams_audience_denied")
        if review_content_digest(source.title, source.body) != route.reviewed_content_digest:
            raise TeamsIntakeDenied("teams_content_denied")

    @property
    def correlation_key(self) -> str:
        """Private stable source identity, deliberately excluding message revision."""
        source = self.envelope
        return sha256_digest(_canonical({
            "installation_id": self.route.installation_id,
            "tenant_id": source.tenant_id, "channel_id": source.channel_id,
            "thread_id": source.thread_id, "message_id": source.message_id,
        }).encode("utf-8"))

    @property
    def digest(self) -> str:
        """Bind frozen intent and complete configured route separately from key."""
        return sha256_digest(_canonical({
            "envelope_digest": self.envelope.digest, "route_digest": self.route.digest,
        }).encode("utf-8"))

    def to_json(self) -> str:
        """Return PRIVATE draft JSON; contains no issue-created claim or approval."""
        return _canonical({
            "schema_version": 1, "repository_id": self.route.repository_id,
            "repository_owner": self.route.repository_owner,
            "repository_name": self.route.repository_name,
            "title": self.envelope.title, "body": self.envelope.body,
            "correlation_key": self.correlation_key, "draft_digest": self.digest,
            "envelope_digest": self.envelope.digest, "route_digest": self.route.digest,
            "state": "draft", "offline_only": True, "execution_enabled": False,
            "issue_creation_enabled": False, "authentication": "unknown",
        })

    def revalidate(self, envelope: TeamsEnvelope, route: TeamsRoute) -> TeamsIssueDraft:
        """Compare against retained original; never overwrite or adopt drift.

        Changed revision/content/route/audience requires new review, not reuse.
        No terminal or durable state is claimed by this pure comparison.
        """
        candidate = prepare_issue_draft(envelope, route)
        if candidate.digest != self.digest:
            raise TeamsIntakeDenied("teams_correlation_conflict")
        return self

    def bind_capture(self, snapshot: GitHubIssueSnapshot) -> GitHubIssueSnapshot:
        """Check separately supplied normalized capture; never invent an issue.

        Reuse the unchanged GitHub schema. Author/number/time remain supplied,
        not authenticated. The caller may pass this capture and a separately
        prepared discover manifest to OfflineGitHubIntake in a disposable test.
        """
        from fabric_delivery_core.github_intake import GitHubIssueSnapshot

        if (
            type(snapshot) is not GitHubIssueSnapshot
            or snapshot.repository_id != self.route.repository_id
            or snapshot.repository_private is not True
            or snapshot.title != self.envelope.title or snapshot.body != self.envelope.body
        ):
            raise TeamsIntakeDenied("teams_capture_mismatch")
        return snapshot


def prepare_issue_draft(envelope: TeamsEnvelope, route: TeamsRoute) -> TeamsIssueDraft:
    """Transform supplied minimal intent only; perform no I/O or live admission."""
    return TeamsIssueDraft(envelope, route)
