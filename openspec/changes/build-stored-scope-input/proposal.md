## Why

The existing historical scope verifier checks signed input digests/size, but
cannot inspect an external storage object. The new immutable input store
checks local bytes, but authenticates no signed seal. A concrete read-only join
must bind the verified seal's storage UUID and window to the actual object.

## What Changes

- Separate optional trusted-host reader using the unchanged historical
  `verify_scope` and existing strict signed-record extraction helpers.
- Require original immutable reference, protected store snapshot, raw signed
  chain/current context and bounded actual clock before returning private bytes.
- Recheck storage after verification; require exact verified object/request/
  digest/size and freeze-before-seal/expiry containment.

## Non-goals

No fresh scope/counter consumption, issuer, signature creation, native grant,
ledger write, upload/source acquisition, model/CLI integration or live service.
Supplied context/pins/clocks remain externally authenticated host prerequisites.

## Impact

New optional package, synthetic real-signature integration tests and operator
guide. Existing verifier/store/core/CLI APIs and live gates remain unchanged.
