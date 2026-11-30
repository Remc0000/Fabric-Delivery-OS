# Offline Teams intent → private issue draft

`fabric_delivery_teams_intake` is a **real, pure library adapter**, not a running
Teams bot, Graph client, webhook, GitHub writer or approval service. It transforms
one explicitly supplied minimal intent envelope into a private issue draft with
correlation metadata. It can check a separately supplied normalized issue capture
for the existing [proposed-only GitHub intake](offline-github-intake.md).
Actual collection, issue creation and Teams feedback remain disabled.

The human's 2026-11-30 continuation authorizes this code and synthetic tests.
The [earlier Teams contract](../openspec/changes/specify-offline-teams-intake/specs/teams-intake-contract/spec.md)
still governs the missing live boundaries. No new dependencies, CLI, services,
credential acquisition, registry migration or authorization-store join is added.
Root README is intentionally left to its parallel owner.

## What goes in

`TeamsEnvelope` is **not** raw Teams/Bot Framework/Graph JSON. Exact schema-1
fields are `schema_version`, `tenant_id`, `channel_id`, `thread_id`, `message_id`,
`revision`, `source_audience_id`, `issue_audience_id`, `title`, `body`,
`content_kind`. All are explicit; only `schema_version` has a constructor default.
All JSON fields are mandatory. IDs/revision/audience pins use 1–128 ASCII letters,
digits, underscores or hyphens. These are installation-normalized opaque IDs,
not display names, real Teams wire identifiers, recipient enumeration or identity
proof. A future authenticated boundary must establish their exact mapping.
No actual message reads or live-ID normalization is implemented here.

Raw input is at most 16,384 UTF-8 bytes before parsing. Duplicate, unknown, missing,
nested, nonfinite, unsupported-version and wrongly typed fields are rejected.
Typed construction has tighter intrinsic field bounds. Title is 1–160 characters;
body is 1–2,000. Only ASCII letters/digits, spaces and `. , ! ? ( ) ' -` are allowed,
with no leading/trailing whitespace. Links, mentions, attachments, HTML/Markdown,
code, paths, hidden controls and line breaks are rejected **as a whole**, never
silently stripped. `content_kind` must be exactly `minimal-intent`.

This intentionally narrow prose validator is **not a secret detector, semantic
data classifier or general Teams-message sanitizer**. Secrets and business rows
can also look like prose. An independently supplied exact reviewed-content digest
must match title/body. A trusted operator must review permitted minimal intent
and data classification outside this adapter; never compute that policy pin
automatically from unreviewed inbound text and call it approval. Do not feed real
Teams messages, source records, credentials or logs into this offline slice.
Unsupported material needs a separately reviewed minimal envelope, not retries
with silently removed fields.

`TeamsRoute` is a separate trusted-caller typed object with exact installation,
tenant/channel, both audience pins, numeric repository ID, explicit owner/name,
`repository_private=True` and `reviewed_content_digest`. Its schema is version 1.
There is no repository supplied by the envelope, URL, last-used default, public
route, fallback, authentication-success Boolean or permission to write.
Mismatching source/issue audience pins deny independently. A matching assertion
does not prove current private visibility, access, membership or collection
authority. This offline transform is permitted only for supplied synthetic or
otherwise separately authorized inputs; it is not a live eligibility gate.

## Minimal synthetic use

From a checkout, with `src` on `PYTHONPATH` (or an already reviewed installation):

```python
from fabric_delivery_teams_intake import (
    TeamsEnvelope, TeamsRoute, prepare_issue_draft, review_content_digest,
)

# Synthetic operator-reviewed minimal text, NOT an arbitrary captured message.
title = "Synthetic pipeline concern"
body = "Please propose investigation. This is not execution approval."
route = TeamsRoute(
    installation_id="installation-synthetic",
    tenant_id="tenant-synthetic",
    channel_id="channel-synthetic",
    source_audience_id="source-private-v1",
    issue_audience_id="issue-private-v1",
    repository_id=1001,
    repository_owner="synthetic-owner",
    repository_name="synthetic-private",
    repository_private=True,
    reviewed_content_digest=review_content_digest(title, body),
)
envelope = TeamsEnvelope(
    tenant_id="tenant-synthetic",
    channel_id="channel-synthetic",
    thread_id="thread-synthetic",
    message_id="message-synthetic",
    revision="revision-1",
    source_audience_id="source-private-v1",
    issue_audience_id="issue-private-v1",
    title=title,
    body=body,
    content_kind="minimal-intent",
)
draft = prepare_issue_draft(envelope, route)
private_draft_json = draft.to_json()  # PRIVATE. Do not log, publish or send to Teams.
assert draft.revalidate(envelope, route) is draft
```

In the synthetic E2E tests only, a separate `GitHubIssueSnapshot` represents an
externally supplied capture:

```python
# These three objects are separately supplied, not created or discovered here:
# snapshot: exact GitHubIssueSnapshot
# registry: fresh disposable SQLiteRequestRegistry with explicit private policy
# manifest: complete explicit initial discover ExecutionManifest
from fabric_delivery_core.github_intake import OfflineGitHubIntake

checked_capture = draft.bind_capture(snapshot)
receipt = OfflineGitHubIntake(registry).register(checked_capture, manifest)
assert receipt.state == "proposed"
```

`bind_capture` requires exact private numeric repository ID/title/body and returns
the original capture without adding Teams fields. It invents no issue number,
timestamp, author, GitHub success receipt or request ID. It does **not** verify
owner/name against GitHub, authenticate that issue or prove it was created by this
intent. The separate [bounded issue observer](bounded-issue-capture.md) has its own
contract; it is not called here. All capture attribution remains untrusted.
Registry admission independently enforces route/policy, discover-only action,
effects, lifetime and request-ID replay denial. Capture, draft and manifest-input
digests are distinct; matching text is not an execution manifest or human scope.
Do not invoke the example against actual installation state under this build scope.

## Correlation, drift and output boundaries

- Private correlation key binds installation + source tenant/channel/thread/message,
  excluding revision so an edited message has the same source identity.
- Draft digest binds every envelope and route field, including revision, audiences
  and independently reviewed content. Duplicate identical input produces identical
  output. `revalidate` compares against the retained original and denies drift;
  it never overwrites/adopts a revised mapping.
- This is **not durable idempotency**. Retain the original privately; losing it,
  restarting or calling `prepare_issue_draft` again establishes no replay protection.
  Registry uniqueness is by request ID, not Teams correlation. A new manifest ID
  could register the same capture again. A future live coordinator must independently
  prevent that before any write, preserve confirmed outcomes, and quarantine
  ambiguous writes without blind retry. This adapter cannot clear unknown outcomes.
- Pure comparison has no terminal state or burn. Existing registry revalidation
  still permanently invalidates observed capture/manifest/policy drift. Restoring
  old draft/capture bytes cannot revive that registry proposal.
- Draft JSON contains private content, route and digests. It is not safe feedback.
  It always says `state: draft`, `offline_only: true`, `execution_enabled: false`,
  `issue_creation_enabled: false`, `authentication: unknown`. Reprs and closed
  `TeamsIntakeDenied` diagnostics omit private values; serialization does not.
  Caller-side logging/traceback locals and host isolation remain external concerns.
- Even the existing detail-free proposed receipt must not be posted without
  separately authenticated current audience/content authorization. No status,
  confirmation card, preview, notification, navigation URL or public mapping is sent.
- Approval-looking prose is inert, not executable, not an instruction to an LLM and
  not a grant. No models, tools, grants, spend reservations or outbox work are invoked.

## Exact blockers before any live setup

No commands in this guide install apps, grant scopes or start listeners.
Each item below requires separate design/review and explicit human authorization:

1. Select the actual product route and record tenant/app/tool version and operation
   support. Standard GitHub Teams app support does not prove Channel Agent/MCP
   GitHub writes. Verify route-specific licenses, rollout and IT permission only
   for that route. No such tenant evidence was collected for this slice.
2. Provide authenticated bounded source ingress and normalized immutable event/
   revision/initiator mapping. Establish collection authority **before collecting**;
   visibility of a message is insufficient. Supply private retention, custody,
   host ACLs and revocation policy. No real messages/history/attachments may be
   fetched from a source link or this envelope.
3. Pin exact private owner/name/numeric repository identity from independently
   verified current metadata and least-privilege write access. Prove every source
   and issue recipient is authorized, including guests/shared channels, separately
   from sender access. Review exact minimal content/destination. A local pin is
   neither authentication nor an access grant; do not add flags to bypass this.
4. Prove pre-output enforcement for automatic confirmation cards, subscriptions,
   unfurls and any feedback/model recipient; otherwise leave those surfaces off.
   Keep GitHub cloud-agent sessions isolated/disabled. No broad OAuth/admin grant,
   human credential delegation, model route or fallback identity is implied.
5. Implement/review a durable trusted correlation and once-intent creation boundary
   with post-write ambiguity reconciliation and separately verified immutable
   captures. Test duplicates, conflicting revisions/routes, stale events, lost
   confirmations and failure after possible write. Never retry unknown creation.
6. Preserve separate initial exact human scope and native execution gates.
   An issue, app account, `User`/`Bot`, digest, Teams click or OAuth consent is not
   approval. Later specification/build, implementation review, stage and acceptance
   remain separate. Obtain exact live test/deployment/security authorization.

Unknown/missing proof blocks the dependent feature; there is no automatic manual,
public, broader-channel or alternate-repository fallback. GitHub-only operation
remains independent.

## Validation

No tooling installs are needed. In PowerShell from this checkout:

```powershell
$env:PYTHONPATH='src;tests'
$env:PYTHONDONTWRITEBYTECODE='1'
python -B -m unittest -v test_teams_intake test_github_intake test_github_intake_isolation test_request_registry
openspec validate specify-offline-teams-intake --strict --no-interactive
openspec validate add-teams-experience-layer --strict --no-interactive
```

The 16 new tests include strict schema/type/size/unknown input denial, content
limits, route/audience/revision drift, deterministic correlation, supplied capture
mismatch, lazy optional-adapter import, guarded pure transformation and two
synthetic E2E cases through a fresh disposable registry. They prove bounded local
software behavior, not running Teams ingress, issue creation, authenticated
audiences, durable live correlation or human acceptance.
