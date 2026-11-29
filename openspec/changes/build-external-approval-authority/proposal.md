## Why

Native environment history and signed workload observations intentionally cannot
authenticate a person's transaction consent or become execution grants. The
human selected the additional independent, transaction-bound WebAuthn route,
retaining native review and acknowledging operator-reviewed bypass/enrollment
assurance limitations. Permission to enroll is not an enrollment ceremony.

This first software unit establishes a reusable, isolated **read-only verifier**
boundary. It does not build an issuer, ingress service or grant importer.

## What Changes

- Add `fabric_delivery_authority`, a separate optional package, never imported
  or exported by the core, current operator or model paths.
- Strictly parse versioned policy, enrollment, scope/input, challenge, consent
  and authority records. Reject unbound signatures, duplicate keys, malformed
  or oversized JSON/CBOR and metadata-only human assertions.
- Verify root-pinned ES256 JWS and actual WebAuthn assertions using reviewed,
  exactly pinned optional libraries; bind full private records, exact signed
  bytes, actor, credential, challenge domain, request/run/gate and current context.
- Return only nonsecret, execution-disabled verification evidence. Future
  importers must independently verify again against then-current authority.
- Add focused synthetic signed fixtures, negative binding/isolation tests and
  reusable documentation without installation-specific identifiers or finances.

## Capabilities

### New Capabilities

- `external-approval-authority`: strict cryptographic evidence verification
  without a grant, mutation or automatic native approval conversion.

### Modified Capabilities

None. Existing schemas, conversions, broker, ledgers, coordinator, runtime,
CLIs and skill/model boundaries remain unchanged.

## Impact

Only the new authority package, its tests, this specification change, its guide
and narrowly pinned optional dependencies are owned by this unit. No credentials,
real enrollment, source input, network/model/Fabric call, durable replay service,
signer, listener, CLI, authorize/enqueue or deployment is provided. Reviewed
libraries are acquired only through the approved protected dependency feed.
