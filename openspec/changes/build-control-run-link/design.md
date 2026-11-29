## Context and scope

Unit 3 of the private native-authority contract links an admitted request to the
single run created by a direct workflow dispatch. The existing core already has
`RegisteredControlRun`, the native/OIDC read verifiers and the analysis-only
broker; none of them dispatches. The parallel authority package verifies signed
records but exposes no authenticated admission/request-source interface that this
unit can consume. This change does not invent one.

The new package is standard-library only, optional and imported by nothing in the
base package, model runtime, operator CLIs or authority package.

## Trust boundary

```text
trusted host code (privileged caller; NOT an agent tool)
  DispatchContract (private reviewed config)  DispatchRequest (caller-asserted)
        |                                           |
        v                                           v
  RunLinkStore.dispatch_once -- exclusive fsynced intent file (one per request)
        |   fixed FixedRequest objects (no credential headers)
        v
  host-supplied TrustedRunLinkTransport.send  <- authenticates itself; unknown here
        |   FixedResponse (status, final URL, headers, bounded bytes)
        v
  strict parser + fixed-path metadata checks -> terminal receipt + RunLink
        (execution_enabled=false, live installation authentication unknown)
```

- The transport is a privileged trusted dependency owned by the host. The package
  ships no HTTP client, token provider, credential callback, environment lookup or
  CLI. A token string or private key is never a parameter or JSON field. The
  package never infers App/installation provenance from response content, a user
  login, actor IDs or a token prefix.
- `DispatchRequest` digests, stage and not-after come from the caller. They are
  recorded as `admission_provenance: caller_asserted_unauthenticated` until a
  separately reviewed authenticated admission interface exists. No caller
  "verified"/"approved" boolean is accepted.
- `RUN_REGISTERED` means "this host's transport returned a strictly valid 200 for
  this POST and fixed metadata reads matched". It is not authentication of the
  transport, admission, App, installation, human approval or a grant.

## Fixed wire profile

- Origin `https://api.github.com`; HTML origin `https://github.com`.
- POST `/repos/{owner}/{repo}/actions/workflows/{workflow_id}/dispatches` with a
  numeric workflow ID, headers `Accept: application/vnd.github+json`,
  `X-GitHub-Api-Version: 2026-03-10`, fixed `User-Agent` and
  `Content-Type: application/json`, and canonical body
  `{"inputs":{"<name>":"<opaque>"},"ref":"<branch>"}`. The opaque value is 32
  URL-safe characters from `secrets`; callers cannot supply inputs.
- Branch ref is the short branch name as documented ("branch or tag name"). Only
  `refs/heads/...` contracts are supported; tags are refused because run metadata
  semantics for tags are not pinned here and the downstream native policy is
  branch-only. A SHA ref is never sent.
- Fixed GETs, all with the same headers and no body: repository, workflow,
  contents of the workflow path at the full commit, `git/ref/heads/{branch}`, and
  `actions/runs/{returned id}`. No list, search, pagination, redirect following
  or returned-URL dereference.
- Responses: final URL must equal the request URL; header names are unique
  case-insensitively; JSON content type; an `X-GitHub-Api-Version-Selected` value,
  if present, must equal the pinned version (a local defensive assumption only:
  the official dispatch documentation does not promise this response header, so
  its absence is accepted and its presence is not evidence of anything else);
  body at most 1 MiB, UTF-8, strict
  JSON (duplicate keys, NaN/Infinity and non-integer numbers refused).
- Dispatch 200 body keys must be exactly `workflow_run_id`, `run_url`,
  `html_url`; the ID is a non-boolean positive signed-64-bit integer and URLs must
  equal the fixed `api.github.com/repos/{owner}/{repo}/actions/runs/{id}` and
  `github.com/{owner}/{repo}/actions/runs/{id}` strings. Owner/repo must be
  configured in GitHub's canonical case. Additive response fields fail closed.

## State and files

Per request a key `sha256(request_id)` names files in one private local
directory, created with `O_CREAT|O_EXCL`, written once, flushed and fsynced (the
parent directory is fsynced on POSIX; Windows has no directory fsync):

1. `<key>.intent.json` — dispatch ID, contract digest, request binding, body
   digest, API version and pre-dispatch `dispatched_at`. Written before any read
   or POST. A second attempt for the same request is refused (`burned`).
2. `run-<repository_id>-<run_id>.claim` — written before registering, so one
   returned run cannot be linked to two requests.
3. `<key>.terminal.json` — `RUN_REGISTERED`, `DENIED` or `UNKNOWN` receipt.

Intent without terminal is reported `UNKNOWN` (in-flight, crashed or lost). A
transport error/timeout during POST, a legacy 204, any non-200 or malformed 200
is `UNKNOWN` with no further request. Failures after a strictly valid run ID are
`DENIED` with the observed run ID retained for reconciliation; the run is not
linked. Pre-dispatch drift is `DENIED` without POST. Storage failure after the
POST leaves the intent burned. Exceptions not declared by the transport contract
propagate and also leave the intent burned. No five-file or cross-ledger
atomicity is claimed; no broker, registry, grant, spend or outbox method is
called; no reservation refund exists.

## Known limits (not fixed by this unit)

- Once-only is per caller-supplied `request_id`, not per manifest. Because
  authenticated admission does not ship, the same manifest submitted under a
  fresh caller request ID can produce an extra control run. No automatic
  manifest-to-request-ID authority claim, dedupe index or ownership is made;
  preventing this belongs to the separate authenticated admission unit.
- Windows: each file is flushed and fsynced, but directory-entry/power-loss
  durability is NOT verified (Python has no Windows directory fsync; POSIX
  directory fsync is not Windows proof). No absolute NTFS crash-durable
  once-only guarantee and no live security guarantee is claimed; exclusive
  create is tested only in-process with synthetic threads and crashes.

## Metadata verification

For the exact returned run: `id`, `repository.id`, `head_repository.id`,
`workflow_id`, `path`, `event == workflow_dispatch`, `head_branch`, `head_sha`
equal to the frozen commit, `run_attempt == 1`, `referenced_workflows` empty,
status in `requested|queued|pending|waiting|in_progress` with null conclusion,
and `created_at` within `[dispatched_at - 5s, now + 5s]`. Repository ID/owner
ID/full name, workflow ID/path/`active`, workflow bytes digest and branch head
(type commit, exact SHA) are checked before the POST, and workflow plus branch
again after the run read. Native approval time is never guessed.

`RunLink.expires_at = min(not_after, dispatched_at + max_run_age_seconds)`;
registration at or after expiry denies.

## Read-only verification

`verify_known_run` loads a stored `RUN_REGISTERED` receipt, requires the same
contract digest and re-reads fixed workflow/branch/run metadata. It returns an
execution-disabled observation and writes nothing. Denied, unknown, missing or
tampered receipts are refused; it never dispatches or searches.

## Alternatives rejected

- Searching runs by time/title/actor after 204 or timeout: unsafe adoption.
- Shipping a `requests` client with a token provider: no reviewed App
  provenance or authenticated admission exists; would be success-shaped.
- Accepting a `verified` flag or JSON-supplied admission: forbidden by contract.
