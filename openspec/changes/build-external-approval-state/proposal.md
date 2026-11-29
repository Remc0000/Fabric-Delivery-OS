# Bounded external approval state

## Why
The optional verifier checks a supplied snapshot without durable nonce/decision
or counter consumption. Add a separate local state subunit without modifying
the reviewed authority/control sources or implying live human authority.

## What Changes
- Fresh, immutable execution-consent challenge preparation and one-use local
  consumption with actual unit1 re-verification inside the SQLite transaction.
- Exact credential/key/epoch counters, permanent replay IDs and digest-only
  receipts; conservative fail-closed crash/commit guard.
- Explicit unsupported fresh-scope join and authenticated-source boundaries.
- Focused ephemeral-key tests and source-hash-bound ordinary D: receipts.

## Capabilities
### New Capabilities
- `external-approval-state`: bounded private local challenge/consumption state.

### Modified Capabilities
None. Unit1, control, legacy and all dependency/root-document paths stay unchanged.

## Impact
New isolated stdlib-base package, one focused test module, one guide and this
change only. No CLI/service/issuer/importer/grant/live operation or migration.
