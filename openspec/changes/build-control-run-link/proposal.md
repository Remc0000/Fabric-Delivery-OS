## Why

The human selected the full-OS target with the supplemental route (native GitHub
approval AND an independent transaction-bound WebAuthn decision) and authorized
bounded software build/tests on 2026-11-29. The private native-authority
contract's unit 3 ("native link") needs a narrow, durable association between an
already admitted private request and exactly one GitHub workflow run, using the
versioned `2026-03-10` dispatch response that returns the created run ID.

No authenticated scope-admission or request-source interface exists yet. This
change therefore delivers only a **software** run-link unit behind a host-owned,
externally authenticated transport interface. It does not authenticate admission,
the GitHub App/installation, a human, or any grant; it performs no live call.

## What Changes

- Add a NEW optional standard-library package `fabric_delivery_control_dispatch`
  that no base/model path imports. No CLI, agent tool, credential callback,
  token/private-key input, signing or grant API.
- Freeze a typed private `DispatchContract`: repository owner/name/ID, owner ID,
  numeric workflow ID/path, full commit, workflow-bytes digest, exact branch ref,
  gate environment/ID, native/OIDC policy digests, one opaque input name and a
  maximum run age. Tag refs and patterns are explicitly unsupported.
- Bind a caller-asserted `DispatchRequest` (request/manifest/registry/scope
  digests, stage, not-after). It is labelled `caller_asserted_unauthenticated`.
- Build one fixed POST to
  `https://api.github.com/repos/{owner}/{repo}/actions/workflows/{id}/dispatches`
  with `X-GitHub-Api-Version: 2026-03-10`, the branch name and only one internally
  generated random opaque input. Requests never carry credentials.
- Capture an exclusive, fsynced per-request intent BEFORE pre-dispatch reads and
  the single POST. Every outcome is terminal: `RUN_REGISTERED`, `DENIED` or
  `UNKNOWN`. Concurrent, crashed or lost attempts burn the request; there is no
  retry, run search, list/latest correlation, adoption or re-dispatch.
- Strictly parse the exact 200 response (`workflow_run_id`, `run_url`,
  `html_url`). Legacy 204, other statuses, redirects, header/endpoint variants
  and malformed or extended JSON become `UNKNOWN`.
- Verify fixed-path metadata for the exact returned run (repository, workflow,
  event, branch, head SHA, attempt 1, non-terminal status) plus workflow bytes
  and branch head before and after dispatch. Drift denies.
- Persist a schema-1 `RunLink` matching the private contract field set, a
  receipt with `execution_enabled: false`, unknown live installation
  authentication and explicit blockers, and an optional lazy projection to the
  existing `RegisteredControlRun`.
- Allow read-only re-verification of an already registered known run. It never
  dispatches and cannot upgrade a denied/unknown/arbitrary receipt.
- Add synthetic tests and [operator guide](../../../docs/control-run-link.md).

## Capabilities

### New Capabilities

- `control-run-link`: durable one-attempt workflow dispatch intent and exact
  known-run binding through a trusted transport interface, execution-disabled.

## Impact

- New files only: package, one test module, one guide and this change.
- Existing core modules, schemas, CLIs, legacy denials, pyproject and other
  packages are unchanged. The broker, coordinator, registry and grant stores are
  not called.
- Live use still requires authenticated admission, a reviewed authenticated
  App-installation transport, private storage ACLs and separate deployment and
  security approval.
