## Why

The scope/input-seal chain declares an immutable storage object but no concrete
private byte-freezing boundary exists. Supply the missing create-only object
store, not an authenticated upload, scope author, signer or grant issuer.

## What Changes

- Separate optional trusted-host private fixed-D ordinary-directory store.
- Separate guarded single-database schema with one immutable bounded UTF-8
  object per request, generated storage ID and exact digest/reference revalidation.
- Reuse reviewed state transaction/quarantine machinery so uncertain commits
  cannot be adopted merely because complete bytes remain readable.
- Require a protected last-successful snapshot pin on reopen/read; failed final
  guard clear or late return never publishes a new snapshot for unknown rows.
- Synthetic write/read/race/drift/uncertainty proof and matched operator docs.

## Capabilities
### New Capabilities
- `private-input-objects`: create-only private input bytes and exact non-authority references.
### Modified Capabilities
None. Core/CLI/authority/registry/ledger APIs remain unchanged.

## Impact

Reuses existing host path, guarded state persistence and authority scalar grammar.
No SDK/network, actual data ingestion, authenticated human scope, signed seal,
grant, input projection, worker call or live activation.
