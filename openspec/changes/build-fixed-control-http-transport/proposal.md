## Why

The existing once-attempt control run-link protocol has no concrete HTTP
transport. A separate bounded adapter can implement that boundary without
changing admission, durable intents, native approval or authority.

## What Changes

- Add an optional explicit-installation-provider requests transport over one
  validated DispatchContract and the existing FixedRequest/FixedResponse types.
- Permit only exact required repository/workflow/commit/ref/known-run reads and
  the canonical one-opaque-input workflow dispatch body with API 2026-03-10.
- Enforce TLS, no ambient credentials/cookies/proxies, no redirects/retries,
  bounded response/time observations and private closed errors.
- Reuse existing contract/body/header helpers and downstream JSON/run-link
  checks; no old client/core/CLI changes.
- Retain synthetic actual-client plus durable run-link integration evidence.

## Non-goals

No live dispatch, App enrollment/token minting, authenticated admission, human
first scope, policy/clock/App provenance, issuer/importer/grants or host/worker
activation. Transport objects are privileged trusted-host dependencies, never
model tools. Once-attempt persistence remains the existing RunLinkStore's job.
