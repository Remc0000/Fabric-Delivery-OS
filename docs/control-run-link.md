# Control-workflow run link (software only)

`fabric_delivery_control_dispatch` is an optional, standard-library-only,
trusted-host library that records **one** workflow-dispatch attempt per private
request and binds it to the exact run GitHub returns. It is unit 3 software of
the supplemental native-approval route. It is **not** native approval, WebAuthn
confirmation, admission, authentication, an issuer or a grant.

Status: offline software with synthetic tests. No live dispatch has been made.
`execution_enabled` is always `false` and live installation authentication is
always reported `unknown`.

## What it does

1. Validates a private `DispatchContract` (repository owner/name/ID, owner ID,
   numeric workflow ID/path, full commit, workflow-bytes digest, exact
   `refs/heads/` branch, gate environment/ID, native/OIDC policy digests, one
   opaque input name, maximum run age) and a `DispatchRequest` (request UUID,
   manifest/registry/scope-evidence digests, stage, not-after).
2. Exclusively creates and fsyncs `<sha256(request_id)>.intent.json`.
3. Reads fixed repository, workflow, workflow contents at the commit and branch
   head through the host transport; any mismatch is `DENIED` without POST.
4. Sends one POST to
   `https://api.github.com/repos/{owner}/{repo}/actions/workflows/{id}/dispatches`
   with `X-GitHub-Api-Version: 2026-03-10` and body
   `{"inputs":{"<name>":"<random opaque>"},"ref":"<branch>"}`.
5. Accepts only a strict 200 body with exactly `workflow_run_id`, `run_url` and
   `html_url` at the fixed URLs; then reads the exact run and re-checks
   workflow/branch. Success writes a run claim and a `RUN_REGISTERED` receipt
   containing a `RunLink`.

Reference: [Create a workflow dispatch event (2026-03-10)](https://docs.github.com/en/rest/actions/workflows?apiVersion=2026-03-10#create-a-workflow-dispatch-event)
and [Get a workflow run](https://docs.github.com/en/rest/actions/workflow-runs?apiVersion=2026-03-10#get-a-workflow-run).

## Outcomes (all terminal)

| Situation | State | Further requests |
|---|---|---|
| Intent already exists (repeat, concurrent or crashed attempt) | refused `run_link_attempt_burned` | none |
| Pre-dispatch drift or read failure | `DENIED`, no POST | none |
| POST transport error/timeout, legacy 204, other status, redirect, header variant, malformed/extended JSON | `UNKNOWN` | none — no search, lookup, adoption or retry |
| Valid run ID but run/branch/workflow mismatch, metadata unavailable, run already linked, expired | `DENIED`, observed run ID retained unlinked | none |
| Intent present, terminal missing | reported `UNKNOWN` | none |
| All checks pass | `RUN_REGISTERED` | read-only re-verification only |

A new run for the same work requires a separately accepted new request after an
authorized human reconciliation shows no duplicate live authority.

## Host integration contract

```python
from fabric_delivery_control_dispatch import (
    DispatchContract, DispatchRequest, RunLinkStore, verify_known_run,
)

store = RunLinkStore(private_directory)          # absolute, local fixed disk
receipt = store.dispatch_once(contract, request, transport, clock=trusted_clock)
observation = verify_known_run(store, contract, request.request_id, transport)
control_run = receipt.run_link.to_registered_control_run()  # needs core github extra
```

- `transport` implements `send(FixedRequest) -> FixedResponse`. It is a
  **privileged trusted dependency** that must authenticate itself as the reviewed
  dispatcher App installation for the fixed origin only, use TLS, follow no
  redirects, bound time/size, never log bodies, and raise
  `RunLinkTransportError` (or `TimeoutError`/`OSError`) on failure. Requests built
  by this package never include credentials; the package never receives a token
  or private key and never infers App/installation provenance from responses,
  user logins, actor IDs or token prefixes. No transport implementation ships.
- `DispatchRequest` values are **caller-asserted**; receipts record
  `admission_provenance: caller_asserted_unauthenticated`. Calling code must come
  from the trusted host after separate authenticated admission. There is no
  verified/approved flag.
- Configure owner and repository names in GitHub's canonical case; returned URLs
  are compared exactly.
- `to_registered_control_run()` lazily imports the core `github` extra and uses
  the pre-dispatch `dispatched_at` and attempt 1. Registering that with the broker
  remains a separate trusted step; this package calls no broker, registry,
  authorization, spend or outbox method.

## Storage and recovery

Files: `<key>.intent.json`, `run-<repository_id>-<run_id>.claim`,
`<key>.terminal.json`, each created exclusively, written once and fsynced (the
directory is fsynced on POSIX only). Use one private, ACL-restricted, local
directory on a durable fixed disk; Python file modes do not prove ACLs. Never
edit, delete or restore files to "retry". An intent without terminal is
`UNKNOWN`: reconcile manually from GitHub audit/run pages, then cancel the stray
run if needed under separate authority. No five-file or cross-ledger atomicity is
claimed.

Durability limit: on Windows each file is flushed and fsynced, but
directory-entry and power-loss durability is **not verified** (there is no
Windows directory fsync here, and the POSIX directory fsync is not Windows
proof). No absolute NTFS crash-durable once-only guarantee and no live security
guarantee is claimed; exclusivity is tested only with in-process synthetic
threads and crashes.

Scope limit: once-only is per caller-supplied `request_id`, not per manifest.
Until authenticated admission ships, the same manifest under a fresh caller
request ID can produce an extra control run. There is no automatic
manifest-to-request-ID authority claim or dedupe.

## Limits and blockers (reported in every receipt)

- `admission_unauthenticated` — no authenticated admission/request-source interface yet.
- `transport_authentication_unverified` — transport identity is the host's responsibility.
- `github_app_provenance_unverified`, `live_installation_authentication_unknown`.
- `native_approval_not_observed`, `execution_authority_absent`.

Tag refs, numeric-ID-less workflow selection, reruns (attempt > 1), returned-URL
dereferencing and additive dispatch-response fields are unsupported and fail
closed. An `X-GitHub-Api-Version-Selected` header that differs from the pin is
refused, but this is a local defensive assumption: the official documentation
does not promise that response header, so its absence is accepted. GitHub run `path` is compared exactly to the configured workflow path.
Branch/tag name collisions are not pre-resolved; the run `head_branch`/`head_sha`
checks bind the result.
