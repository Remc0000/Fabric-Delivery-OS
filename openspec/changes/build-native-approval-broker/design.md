## Context and scope

PR #25 acceptance concerns bounded private-host software only. The separately
selected continuation adds correlation and handoff software, not a live
approval service. Existing `NativeApprovalEvidence` and `GitHubOidcEvidence`
remain observations whose `to_approval_binding()` methods deny.

The broker accepts an existing private immutable `RegistryRequest` only:
`analyze`, exactly `model:invoke` and `private:result`, target environment and
artifact both `None`. It dispatches no workflow and creates no request or grant.
No new host, model, identity, public granting CLI or signing scheme is selected.

## Trust boundary and topology

All APIs are privileged trusted-host library calls, never agent tools or public
callback endpoints. Caller-created classes, JSON and booleans establish types
and consistency, not authentication. The caller must separately authenticate
ingress and maintain authoritative private source, policies and issuer authority.
Policies are loaded from private registration, never accepted from callback data.

```text
private authoritative registry + frozen policies/run
    -> fifth broker metadata file: registration / observation / handoff intent
existing native verifier -> signed OIDC verifier -> native re-verification
    -> execution-disabled joined observation (no grant)
separately authenticated external issuer -> existing authorized grant database
    -> trusted handoff -> existing atomic registry/auth/spend/outbox coordinator
    -> receipt only (no worker/model)
```

The five files must be distinct physical ordinary files on the same reliable
local filesystem and reference the same registry. Existing four-file schemas,
atomicity and host restrictions remain unchanged. No WAL, network storage,
ephemeral/distributed ledger or independent file restore is supported.

## Optional API contract

The new optional modules are `fabric_delivery_core.approval_broker` and
`fabric_delivery_core.approval_handoff`:

The package top level also exports `ApprovalBrokerDenied`,
`ApprovalBrokerSnapshot`, `ApprovalRunRegistration`, `JoinedApprovalObservation`,
`SQLiteApprovalBrokerStore` and `enqueue_external_approval`. Exporting these
symbols does not eagerly load their optional verification dependencies.

| API | Contract |
| --- | --- |
| `ApprovalBrokerDenied.reason` | Closed denial code, no private values or exception payloads |
| `ApprovalRunRegistration(request, control_run, native_policy, oidc_policy, schema_version=1)` | Immutable complete private request/run/policy association; strict `to_json()`/`from_json()` and `digest` |
| `JoinedApprovalObservation(registry_digest, registration_digest, native_evidence, oidc_evidence, observed_at, expires_at, schema_version=1)` | Both original evidence objects; strict JSON/digest; fixed execution-disabled output and ordered unique union of existing blockers |
| `ApprovalBrokerSnapshot(registration, state, observation, reason, receipt)` | Private inspection, not fresh readiness or a credential |
| `SQLiteApprovalBrokerStore(path, registry, *, create=False, clock=None)` | Separate schema-1 metadata store with explicit fresh creation guard |
| `register(registration) -> str` | Immutable digest; unique repository/run/attempt ownership |
| `inspect(request_id)` | Snapshot; interrupted intents report unknown |
| `observe(request_id, current, *, native_verifier, oidc_verifier, token)` | One attempt using stored policies and existing verifiers |
| `enqueue_external_approval(store, current, approval: ApprovalBinding, profile: DispatchProfile, coordinator: SQLiteRegistryDispatchStore) -> ExecutionReceipt` | Existing external authorization only; no worker/model |

Base package imports remain standard-library-only and do not load SDKs, Spark,
Requests, JWT or cryptography. Optional verification dependencies are required
only on explicit use, not for package/module import or API discovery.
Constructing, decoding or inspecting native/OIDC-bound records may import the
existing verification extras to reconstruct their typed records. Such local
operations still make no network call and issue no grant.

Strict schema-1 JSON rejects duplicate/unknown/missing fields, unsupported
versions, wrong scalar types (including booleans as integers), malformed nested
records and changed fixed execution flags/blockers. Canonical serialization
binds every field to its digest; a digest is not an authentication signature.

## Safe file lifecycle

`create=False` checks an existing supported file without creating, migrating,
repairing or adopting it. It is a read-only initialization guard, not a promise
that later privileged `register`/`observe` operations are read-only.
`create=True` exclusively creates a genuinely fresh ordinary file on a local
fixed drive, in a pre-existing private parent directory. Roots, UNC/mapped
network paths, reparse paths, aliases and existing-file adoption are denied.
Unexpected schema objects, identity replacement and unsupported storage deny.
Private ACLs, reliable clocks and physical durability are external prerequisites;
Python path checks do not prove security against privileged coherent rewrites.

## Registration and observation

Registration binds the complete current registry request and native/OIDC policy
digests, manifest, numeric repository/workflow/environment identities, workflow
bytes/commit/ref, run ID, first attempt and pre-dispatch time. Registry state,
policy and request freshness are revalidated. Request or run reuse cannot replace
the association; restoring earlier content cannot revive an attempted operation.

Observation commits `evaluating` before verification or optional transports.
It uses the existing native verifier, existing signed OIDC verifier with a
derived `RegisteredOidcRequest`, then native re-verification. Exact private
request/run/policy bindings and fresh registry state are checked throughout.
The actual GET observation binding/read-sequence digests must not drift across
the native checks. Collection timestamps are not drift keys; the original
time-bearing evidence objects are retained rather than normalized or rewritten.
A custom verifier or supplied evidence is not authentication.

Joined observation time is bounded by the verification interval. Joined expiry
is the minimum of first native expiry, second native expiry, OIDC expiry,
manifest/current-policy expiry, registered `dispatched_at +
native_policy.max_run_age_seconds`, and OIDC `issued_at +
oidc_policy.max_token_age_seconds`. Re-collection never extends those ceilings.
Persisted observation decoding checks the dispatch-age and token-age ceilings,
and revalidation refuses registration beyond the dispatch-age bound. Evidence
does not expose API run creation time; the existing native verifier separately
checks actual API run creation. Token digest and signed `jti`
digest have durable replay protection. Raw JWTs, API responses, reviewer comments
and logs are not stored. Metadata and receipts still contain private identifiers
and must never enter public repository files or Actions logs.

## States and failure semantics

| State | Meaning and permitted continuation |
| --- | --- |
| `registered` | Immutable registration; one observation may be attempted |
| `evaluating` | Durable attempt intent; interruption is unknown, no retry |
| `observed` | Fresh joined metadata only; no grant or READY row |
| `denied` | Permanent closed refusal; no retry or restoration |
| `preparing` | Durable handoff intent before four-file enqueue; interruption is unknown |
| `prepared` | Four-file receipt persisted; not worker execution or reusable authority |
| `unknown` | Ambiguous outcome retained; no retry, adoption or refund |

Concurrent calls must not repeat verification/handoff. Errors after evaluating
intent end denied or unknown; process interruption never resets to registered.
Inspecting persisted preparing/evaluating intent reports unknown rather than
assuming absence of effects, with closed reason `broker_interrupted`.
If observation/receipt completion commits before an exception surfaces, the
attempt transitions from observed/prepared to unknown while retaining bound
metadata/receipt; apparent completion is not adopted as success.

## External-grant handoff and transaction gap

The trusted external issuer must already have authorized the exact
`ApprovalBinding` in the existing authorization database. The broker neither
registers nor authorizes it. The binding must match joined observation digest
through `approval_evidence_digest`, manifest, numeric control repository/run
identity, workflow digest, attempt and gate. The authoritative approval time
comes from that external issuer, never the API collection timestamp; approval
time must be at or after request creation and at or before current time.
At handoff, `now < approval.expires_at <= joined.expires_at`: TTL means remaining
validity/not-after at handoff, not the age of the historical human decision.
An externally authorized approval may predate collection. Do not add a
retrospective restriction comparing `expires_at - approved_at` with
`joined.expires_at - joined.observed_at`. Revalidate current registry, observation
and coordinator bindings.

Commit fifth-file `preparing` intent **before** calling the coordinator.
Its native four-file transaction consumes the existing grant, reserves maximum
spend and writes READY atomically. Only afterward persist `prepared` plus the
returned receipt in the fifth file. There is deliberately no five-file transaction.

A failure after intent, including a committed enqueue whose receipt is lost,
remains ambiguous/unknown. Do not look up and adopt a coordinator receipt,
re-enqueue, reauthorize, reclaim or automatically refund. Freeze further action,
preserve all files and require manual separately authorized reconciliation.
No reconciliation implementation is supplied by this change.

## Unclosed authority and live gates

Durable correlation does not prove administrative bypass is disabled, that a
human rather than a credential-using program approved, exact runtime App
provenance, signed private input content or actual Azure federation. Preserve
the union of existing evidence blockers even when local correlation succeeds.
Joined conversion also denies; no automatic native-to-grant issuer exists.
External authentication-to-grant authority remains missing and separately gated.

Synthetic tests may use disposable records and mocked GitHub/JWKS transports;
they cannot establish production authentication, storage recovery, host IAM or
live runtime readiness. Final software counts must come from supplied evidence,
not forecasts. Human review and all live gates remain unchecked.
Synthetic fixture framework digests must bind actual current source bytes,
including package exports, rather than stale hardcoded pre-broker snapshots.
