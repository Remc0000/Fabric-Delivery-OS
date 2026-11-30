# Native approval broker: private correlation, not an issuer

**Current human decision:** the owner selected
[explicit GitHub-account approval without supplemental WebAuthn](github-human-approval.md)
on 2026-11-30. This changes the desired human assurance route, not this broker's
existing non-issuer API. A trusted native approval integration remains necessary;
do not enable an unsupported conversion or treat observations as grants.

**Software-only; no live activation.** PR #25 accepted the preceding bounded
private-host software. The separately selected broker continuation adds durable
native/OIDC correlation and a handoff of an **already externally authorized**
grant. It does **not** supply the missing actual native-human
authentication-to-grant authority or an end-to-end production platform.

The human accepted this bounded broker software through
[PR #26](https://github.com/Remc0000/Fabric-Delivery-OS/pull/26), squash commit
`186d5c55f8e4368d3843dc4f232542b7abf7f4eb`, on 2026-11-29.
That software acceptance issues no grant and activates no live worker.

See the [proposal](../openspec/changes/build-native-approval-broker/proposal.md),
[design/API contract](../openspec/changes/build-native-approval-broker/design.md)
and [evidence checklist](../openspec/changes/build-native-approval-broker/tasks.md).

## Trusted API topology

One adopter-owned private trusted host holds five distinct physical SQLite files
on the same reliable local filesystem:

| File | Authority |
| --- | --- |
| Existing request registry | Immutable private request and current policy/revocation state |
| Existing authorization database | ALREADY externally authorized human grant |
| Existing spend database | Approved budget/prices and maximum reservation |
| Existing version-2 outbox | Atomic four-file enqueue and subsequent worker coordination |
| New schema-1 broker metadata | Immutable control-run registration, joined observations and handoff intent/receipt |

The broker and coordinator must use the **same registry**. The fifth file is not
part of the four-file atomic transaction. APIs are privileged host-library
methods, not agent tools, listeners or public JSON-granting commands.
Typed objects, callbacks, policy JSON and booleans are not authentication.

The optional modules are `fabric_delivery_core.approval_broker` and
`fabric_delivery_core.approval_handoff`. The package top level exports
`ApprovalBrokerDenied`, `ApprovalBrokerSnapshot`, `ApprovalRunRegistration`,
`JoinedApprovalObservation`, `SQLiteApprovalBrokerStore` and
`enqueue_external_approval`. Base package import stays
SDK/Spark/Requests/JWT/cryptography-free. Existing optional verification
dependencies are needed only on explicit use. Constructing, decoding or inspecting
native/OIDC-bound records may require those extras to reconstruct existing typed
records; this is not an extras-free parsing promise. Those local operations
make no network call or grant. This guide authorizes no installation or network
operation.

## Fresh safe setup

1. Establish a separately reviewed private host/storage/ACL/time configuration.
   Use adopter-owned paths and policies, never public installation identifiers.
   No new host, model or identity choice is made here.
2. Load the existing trusted registry and four-file coordinator through their
   existing APIs. Do not recreate, migrate or restore those files to fit the
   broker; see [registry dispatch storage](offline-registry-dispatch.md).
3. Choose a genuinely absent broker file in a pre-existing private directory on
   a local fixed drive. `SQLiteApprovalBrokerStore(path, registry, create=True,
   clock=trusted_clock)` exclusively creates the new schema-1 file. Existing-file
   adoption, roots, UNC/network/reparse paths and aliases are denied.
4. Reopen supported metadata with default `create=False`. This validates the
   existing file without creating or repairing it. It does **not** make later
   privileged registration/observation calls read-only.
5. Stop on schema/path/identity failure. Do not switch to WAL, network shares,
   ephemeral containers or independently restored files. Filesystem guards are
   not proof of host IAM or protection against privileged coherent rewrites.

These are trusted API setup steps, not an installer or approval to touch real
installation state. This software continuation permits only disposable synthetic
records and mocked transports. No real grants, credentials, API/model/network
calls, listeners or Azure/Fabric operations are authorized.

## Register and observe once

Use an existing immutable `RegistryRequest` with action `analyze`, exact effects
`model:invoke` and `private:result`, and environment/artifact both `None`.
Construct `ApprovalRunRegistration(request, control_run, native_policy,
oidc_policy, schema_version=1)` only from authoritative private state.

- `control_run` is the existing `RegisteredControlRun`: `request_id`,
  `manifest_digest`, `policy_snapshot_digest`, numeric `repository_id`, `run_id`,
  `run_attempt` and `dispatched_at`. Attempt must be 1.
- Native and OIDC policies retain their complete existing exact fields and
  digests; see [native verification](native-approval-verifier.md) and
  [signed workload verification](github-oidc-verifier.md). Subject, audience,
  repository/workflow/gate IDs and workflow bytes/ref are explicit private pins.
  Callback-supplied policy replacement is not supported.
- `store.register(registration)` returns its immutable digest. Request/run
  association cannot be overwritten, reused or adopted.
- `store.observe(request_id, current, native_verifier=..., oidc_verifier=...,
  token=...)` commits evaluating intent before native verification, signed OIDC
  verification and native re-verification. Use the actual existing verifiers in
  separately approved integrations; synthetic fixtures are not authentication.

Joined evidence retains `registry_digest`, `registration_digest`,
`native_evidence`, `oidc_evidence`, `observed_at`, `expires_at` and schema version
1. Registration and join provide strict JSON round trips and canonical `digest`.
The join additionally exposes fixed `execution_enabled=False` and the unique
native-then-OIDC blocker union.

Native API observation bindings/read-sequence digests must agree across checks;
collection times are not drift keys. Registry/policy validity and evidence/token
freshness are rechecked. Joined expiry is the minimum of **all** these ceilings:
first native expiry, second native expiry, OIDC expiry, manifest/current-policy
expiry, registered dispatch time plus native maximum run age, and OIDC issued
time plus maximum token age. None is refreshed upward. Persisted decoding checks
the dispatch/token-age ceilings; revalidation refuses registration beyond the
conservative dispatch-age bound. The existing native verifier separately checks
actual API run creation time. Handoff cannot outlive the verification-age window.
Signed JTI and token-digest reuse deny durably.
No raw JWT, API response, reviewer comment or log is persisted.

All three evidence `to_approval_binding()` conversions remain unsupported.
The new join raises `ApprovalBrokerDenied` with
`reason="broker_authorization_unsupported"`. Digests prove consistency, not who
authenticated an approval. Private observation metadata must not enter public
repository files or Actions logs.

## External grant handoff: no automatic issuer

`approval_handoff.enqueue_external_approval(store, current, approval, profile,
coordinator)` returns the existing `ExecutionReceipt`. It requires an
`ApprovalBinding` that is **already externally authorized** in the existing
authorization database; it never calls that database's register/authorize APIs.
No safe turnkey grant-creation example exists in this broker.

The external issuer must separately authenticate and authorize the human
decision. The binding's `approval_evidence_digest` must equal the exact joined
observation digest, with matching manifest, control repository, workflow digest,
run, attempt and gate. The issuer supplies `approved_at`; never infer it from an
API collection or environment timestamp. Approval time must be between request
creation and current time, but may predate collection. At handoff,
`now < approval.expires_at <= joined.expires_at`. TTL means **remaining validity**
at handoff, not retrospective human-decision age: do not compare total duration
since `approved_at` with the joined observation duration. Current registry,
profile and coordinator bindings are revalidated.

Sequence:

1. Commit fifth-file `preparing` intent.
2. Invoke existing coordinator enqueue: grant consumption, maximum spend
   reservation and READY commit atomically across the **four** existing files.
3. Persist fifth-file `prepared` receipt afterward.

This is **not five-file atomicity**. No worker/model is invoked by handoff.
Neither observation, snapshot nor receipt is fresh execution authority. The
[private runtime host](private-agent-host.md) still needs separate live approvals.

## State, pause and reconciliation

`store.inspect(request_id)` returns
`ApprovalBrokerSnapshot(registration, state, observation, reason, receipt)`.
`ApprovalBrokerDenied.reason` exposes a closed code, not raw private exceptions.

| State | Operator meaning |
| --- | --- |
| `registered` | Frozen association; one observation attempt available |
| `evaluating` | Verification intent committed; interruption inspects as unknown |
| `observed` | Joined metadata only, execution disabled |
| `denied` | Permanent refusal; do not retry or restore old content |
| `preparing` | Handoff intent committed; interruption inspects as unknown |
| `prepared` | Receipt persisted, not proof of worker/model execution |
| `unknown` | Ambiguous attempt; no retry/adoption/refund |

After intent, any failure or receipt loss may leave unknown state even if the
four-file enqueue committed. Preserve all five files, stop further attempts and
request **manual separately authorized reconciliation**. Do not re-enqueue,
look up/adopt a receipt, reauthorize, reclaim, reset state or refund automatically.
No reconciliation endpoint or distributed recovery protocol is supplied.
Interrupted intents inspect unknown with reason `broker_interrupted`. If completion
commits before an exception, observed/prepared becomes unknown while retaining
bound metadata/receipt, not adopting success.

## Boundaries and evidence

Durable correlation does not authenticate human credentials, verify disabled
administrative bypass, establish exact runtime App provenance, sign private
inputs or prove live Azure federation. The private authenticated ingress,
authoritative source/policy and external issuer remain separately gated; there
is no invented attestation/signer workaround. Existing blockers remain in the
joined result, including those whose wording predates this local correlation.

Only static documentation checks are performed by this documentation worker.
Final parent-supplied proof on 2026-11-29:

- Full source: **442 passed, zero skips**, 116.399 seconds.
- Full clean installed: **442 passed, zero skips**, 115.864 seconds, outside
  checkout with tests-only `PYTHONPATH`. Runs used separate D: TEMP directories.
- All **26 packaged Python files** match source. Fresh offline wheel installer
  exited 0 using **33 approved local wheels**.
- Fresh base import loaded no Requests/JWT/cryptography/Agent Framework/Azure/
  OpenAI/httpx2/Spark modules.

The **45 new cases** (32 native/handoff, five isolation, eight host-script)
are already included in 442, not added to it. Isolation checks preserved
execution-disabled CLI behavior without broker/handoff/worker calls or private
argument echoes. Eight host-script cases established 31 actual local refusals;
older-Python refusal remains unproved in the prior host checklist's item 3.6.
Two initial software-review findings were withdrawn after exact-contract
clarification; no significant correctness bug or source fix was reported.

No real model, GitHub or real installation-state operation occurred.
Human review/acceptance and live authorization gates remain unchecked. Software,
packaging, synthetic mocks or a native smoke run are not production
authentication, storage certification or permission to activate the host.
