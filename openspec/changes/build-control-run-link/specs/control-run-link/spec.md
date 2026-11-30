## ADDED Requirements

### Requirement: Optional isolated trusted-host package
The system SHALL provide `fabric_delivery_control_dispatch` as an optional
standard-library package that no base, model-runtime, operator CLI or authority
module imports. It SHALL expose no CLI, agent tool, credential callback, token or
private-key parameter, signing or grant API. Errors SHALL expose only closed
`RunLinkDenied.reason` codes without paths, bodies or provider messages.

#### Scenario: Base import isolation
- **WHEN** the base package is imported
- **THEN** the run-link package is not loaded
- **AND** importing the run-link package loads no HTTP, JWT or crypto dependency.

#### Scenario: Credential-shaped input
- **WHEN** a caller attempts to supply a token, authorization header or verified flag
- **THEN** no parameter accepts it and request objects carrying credential headers are refused.

### Requirement: Frozen dispatch contract and caller-asserted request binding
`DispatchContract` SHALL bind repository owner/name/ID, owner ID, numeric workflow
ID, workflow path, full commit, workflow-bytes digest, an exact `refs/heads/`
branch, gate environment/ID, native/OIDC policy digests, one opaque input name
and maximum run age. `DispatchRequest` SHALL bind request UUID, manifest,
registry and scope-evidence digests, stage and not-after, and SHALL be recorded
as caller-asserted and unauthenticated.

#### Scenario: Unsupported ref or invalid field
- **WHEN** a tag, pattern, SHA ref, boolean identifier or malformed digest is supplied
- **THEN** construction is refused before any intent or request.

### Requirement: Fixed public opaque dispatch request
The system SHALL send at most one POST to the fixed
`https://api.github.com/repos/{owner}/{repo}/actions/workflows/{id}/dispatches`
path with `X-GitHub-Api-Version: 2026-03-10`, the short branch name and exactly
one internally generated random opaque input. It SHALL NOT place private code,
prompt, manifest, digest, scope or configuration in the public body, and SHALL
NOT add credential headers.

#### Scenario: Public body content
- **WHEN** a dispatch request is built
- **THEN** the body contains only `ref` and the single allowlisted opaque input.

### Requirement: Durable one-attempt intent with terminal outcomes
The system SHALL exclusively create and fsync a per-request intent before any read
or POST. Each request SHALL have exactly one attempt; outcomes SHALL be terminal
`RUN_REGISTERED`, `DENIED` or `UNKNOWN`. An intent without terminal SHALL report
`UNKNOWN`. No retry, run search, list or latest-run correlation, adoption or
re-dispatch SHALL occur. Once-only SHALL be scoped to the caller-supplied request
ID only; the system SHALL NOT claim manifest-level once-only or any
manifest-to-request-ID authority, and SHALL NOT claim Windows directory or
power-loss durability.

#### Scenario: Same manifest under a fresh request ID
- **WHEN** a caller submits the same manifest digests under a new request ID
- **THEN** a separate attempt is possible and nothing reports it as deduplicated or admitted.

#### Scenario: Concurrent attempts
- **WHEN** two callers dispatch the same request concurrently
- **THEN** exactly one POST is possible and the other attempt is refused as burned.

#### Scenario: Crash or lost response
- **WHEN** the POST response is lost, times out or the process stops after intent
- **THEN** the request is `UNKNOWN` and later attempts are refused without lookup.

### Requirement: Strict versioned dispatch response
Only HTTP 200 from the exact URL with unique headers, JSON content type, a
matching selected API version if present (a local defensive check, not an
official response guarantee) and a strict body of exactly
`workflow_run_id`, `run_url` and `html_url` SHALL yield a run ID. The ID SHALL be
a non-boolean positive signed-64-bit integer and both URLs SHALL equal the fixed
strings for that ID. Legacy 204, other statuses, redirects and malformed,
duplicate-key, non-finite or extended JSON SHALL be `UNKNOWN`.

#### Scenario: Legacy no-content response
- **WHEN** the dispatch returns 204
- **THEN** the outcome is `UNKNOWN` and no metadata or search request follows.

### Requirement: Exact known-run metadata and drift checks
Before the POST the system SHALL verify repository, workflow, workflow bytes and
branch head; after a valid run ID it SHALL verify the exact run's repository,
workflow, path, event, branch, head SHA, attempt 1, empty referenced workflows,
non-terminal status and creation time, and re-verify workflow and branch.
Pre-dispatch failure SHALL be `DENIED` without POST; post-dispatch failure SHALL
be `DENIED` retaining the observed run ID unlinked. One run SHALL link to at most
one request.

#### Scenario: Branch drift after dispatch
- **WHEN** the branch head differs after the run read
- **THEN** the link is denied and the run is not registered.

#### Scenario: Run replay across requests
- **WHEN** a second request receives an already linked run ID
- **THEN** it is denied without replacing the first link.

### Requirement: Execution-disabled records and read-only verification
Receipts SHALL be strict schema-1 JSON with `execution_enabled: false`, live
installation authentication `unknown`, caller-asserted admission and fixed
blockers. `RunLink` SHALL use the private contract's exact field set. Read-only
known-run verification SHALL require a stored `RUN_REGISTERED` receipt and the
same contract, write nothing, and never dispatch or upgrade other receipts.

#### Scenario: Attempt to verify a denied or tampered receipt
- **WHEN** the stored receipt is denied, unknown, missing or altered
- **THEN** verification is refused and no request is sent.
