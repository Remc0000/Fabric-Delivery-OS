# Coherent local enrollment, scope and consent lineage

## Why

The read-only enrollment/fresh-scope verifiers and consent-only schema-1 store
cannot constitute a cold ceremony sequence. A fresh scope requires a locked
pre-counter, while its completed seal/run link do not yet exist at challenge
issuance. Candidate signatures are not automatic enrollment authority.

## Changes

Add a separate optional schema-2 local store with durable two-nonce enrollment,
an inactive actual-signature candidate, inert pre-dispatch scope preparation,
full locked fresh-scope consumption and an exact spent predecessor for existing
consent verification. Share one active credential counter and preserve the
legacy schema/API behavior through fixed subclass schema identities and private
in-transaction predecessor checks.

## Non-goals

No signer, authenticated ingress, root/human custody attestation, authority
conversion, grant importer, rotation/migration/recovery, deployment or live
enrollment/worker activation. Proposed signed records at preparation are not
accepted roots. All proof uses disposable synthetic keys/state.

## Capabilities

### New Capabilities
- `coherent-ceremony-state`: one local durable ceremony lineage with explicit
  candidate, predecessor, replay, counter and uncertainty semantics.

### Modified Capabilities
- None. Existing schema-1 behavior remains separately supported.
