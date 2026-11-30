# Bounded private issue observation

`fabric_delivery_issue_capture.capture_issue` observes one explicitly selected
private open GitHub issue through the existing `GitHubReadClient`. It does not
poll/listen, admit work, write a registry, call a model, infer first human scope,
create an issue/PR, issue grants or activate agents. Live use remains separately
gated; the implementation evidence uses synthetic HTTP only.

Supply an exact `IssueCaptureTarget`: owner login/numeric ID, repository
name/numeric ID, capture window (1-120 seconds) and normalized snapshot limit
(512-65536 bytes). No target defaults, name-only lookup, public-repository
fallback or URL selected by a response exists. Proposed target values are not
authenticated access/installation policy.

The borrowed client is caller-owned. It requires an externally supplied
short-lived installation-token provider, not personal credentials or `gh`/CLI
fallback. Its existing fixed GitHub.com origin, TLS verification, no ambient
auth, no redirect, bounded JSON and GET-only behavior remain unchanged.
The optional `github` extra is required; importing the capture package itself
remains stdlib-only and is not wired into core/model/CLI paths.

## Four reads, not authority

The sequence is repository → issue → same issue → repository. Before/after
each request, the local observation window must remain monotonic and current.
Both repository responses must match exact owner/repository IDs, names and
Boolean private state. Both issue responses must match exact route/number,
global issue ID, selected title/body/author/update fields and open state.
Pull requests, future update times, unknown/deleted authors and malformed
selected fields are denied without fallback. Additional opaque GitHub fields
are ignored rather than treated as permissions.

Drift/late/error paths return closed sanitized denials and stop; no retry,
refresh, adoption or extra lookup is added. Four is the maximum GET count, not
a hard wall-clock cancellation guarantee: each existing client request can
finish after the local window, which then denies the capture. The external
token provider's provenance/minting behavior and clock health remain unknown.
This observer is stateless: it burns no durable request or replay ID. A separate
caller may initiate a separately allowed new observation; no retry/poll loop or
existing-registry revalidation is supplied by this function.

## Retained software evidence

Fourteen final source cases passed without failures/errors/skips using the
actual existing client with synthetic HTTP responses. The private retained
receipt binds capture source/tests/harness/log hashes before and after. Parent
socket/grant/freeze/enqueue/model guards recorded zero calls; tests separately
guard registry registration. No live credentials, HTTP, model or source access
was exercised. Independent static review found no high-confidence security
vulnerabilities or material bugs; it did not rerun tests. Installed aggregate
proof and human/live acceptance remain separate.

Successful `CapturedIssue.snapshot` is ordinary private normalized data
compatible with `GitHubIssueSnapshot`. Its existing capture digest remains
unchanged. The receipt renders only target/snapshot digests and bounded times,
with execution disabled, human scope unverified and no registry update.
`repr` excludes private issue content. Keep raw snapshots private and untrusted;
never publish them in framework logs or send source/private payloads to models.

Double reads detect selected-field drift, not atomic history or changes that
occur and revert between observations. User/Bot attribution is metadata, not
authenticated reviewer intent. Labels, state, assignments, mutable issue text
and passing observations never replace an authorized human's exact first
substantive scope/revision or later implementation/deployment gates.

## API compatibility and evidence

- [Get an issue](https://docs.github.com/en/rest/issues/issues#get-an-issue);
  GitHub notes issue endpoints can return PRs, identified by `pull_request`.
- [Get a repository](https://docs.github.com/en/rest/repos/repos#get-a-repository).
- [API versions](https://docs.github.com/en/rest/about-the-rest-api/api-versions):
  the reused client's `2022-11-28` version remains supported until 10 March 2028.
  No unrelated version upgrade is made; unsupported responses remain denials.

Fourteen focused tests use the real existing client with synthetic response
streams, including exact four reads, drift, private/owner/route/type/time/size
denials, redirect/duplicate JSON refusal and lazy import boundaries. No live
installation, token/App provenance, privacy classification, authenticated
intake, human approval, host isolation or complete OS acceptance is proved.
