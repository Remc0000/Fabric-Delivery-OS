## Why

The human accepted the bounded private-host software through PR #25, then
explicitly selected native approval linkage software and synthetic tests on
2026-11-29, without live activation. The existing native and signed OIDC
verifiers lack durable correlation with immutable private run registration
and an external-grant handoff to the ready-work coordinator.

This change closes those two **software** gaps. It does not close the missing
actual native-human authentication-to-grant authority. Observations, typed
objects, JSON and caller booleans are not authenticated approval.

## What Changes

- Add an optional trusted-only broker API, strict schema-1 registration/observation
  JSON and digests, and a separate fifth private SQLite metadata file.
- Register only existing immutable requests with action `analyze`, exact effects
  `model:invoke` and `private:result`, and no target environment or artifact.
  Bind the exact first-attempt repository/run/policies before observation.
- Commit evaluating intent before native verification, signed OIDC verification
  and native re-verification. Preserve original observations, compare API binding
  digests rather than collection timestamps, bound expiry and reject replay.
- Add a one-attempt trusted `enqueue_external_approval` handoff of an ALREADY
  externally authorized grant in the existing authorization database. No
  `register`/`authorize` calls on that database and no evidence-to-grant issuer.
- Commit fifth-file preparing intent before the existing four-file atomic
  consumption/reservation/READY enqueue; persist its receipt afterward.
  This is not five-file atomicity. Ambiguity burns the attempt without retry,
  adoption or refund.
- Keep optional dependencies lazy, existing schemas/CLIs intact and base imports
  SDK/Spark/Requests/JWT/cryptography-free. Add synthetic proof and a reusable
  [operator guide](../../../docs/native-approval-broker.md).

## Capabilities

### New Capabilities

- `native-approval-broker`: durable private registration, execution-disabled
  native/OIDC correlation and external-grant software handoff.

### Modified Capabilities

None. Existing evidence conversion remains unsupported and the four-file
coordinator retains its own contract.

## Impact

Only bounded local software and disposable synthetic/mock tests are authorized.
No real grants/state, GitHub runtime/intake/dispatch, network/model calls, Azure
changes, credentials, listeners or Fabric operations are authorized here.
No new hosting, model or identity choice is introduced.

Private authenticated ingress, authoritative source/policy and external issuer
remain separately gated; this proposal invents no attestation or signer scheme.
Administrative bypass, human credential, runtime App, private-input and live
federation proof remain blockers. The runtime host still needs separate live
approvals. Human software review remains unchecked until supplied; document
validation is not production authorization or an end-to-end platform claim.
