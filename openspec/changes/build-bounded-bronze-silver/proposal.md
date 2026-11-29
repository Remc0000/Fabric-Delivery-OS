## Why

The human explicitly authorized design, software and local tests on 2026-11-29
for all ten existing pilot tables, retaining all original columns, from the
explicit `bronze` or compatibility `dbo` source schema into a new `silver` schema
in the same schema-enabled DEV Lakehouse. Main's subsequently authorized
correction makes `bronze` the preferred architecture without relocating data or
inferring a fallback. A reusable,
bounded compiler must express that scope without changing Bronze or treating
past pilot execution as new live authority.

## What Changes

- Add strict schema-1 private contracts, pinned source Delta versions, exact
  expected row counts, finite limits and declared ordered schemas/keys.
- Compile fixed create-only transformation artifacts, a separately frozen
  schema-bootstrap artifact and independent target-validation notebooks.
- Require all-table schema/count/required-value/key/FK preflight before writes.
- Preserve every original column and Bronze metadata without arbitrary casts,
  normalization, filling, renaming, filtering or deduplication.
- Expose `compile_bronze_silver(contract_path, output_directory)` and the fixed
  offline `fabric-delivery compile-bronze-silver CONTRACT --output
  NEW_PRIVATE_DIRECTORY` integration; sanitize closed JSON status.
- Keep partial effects, lack of original SQL-source count proof and separate
  live/human gates explicit.

The human selected preservation of `PasswordHash`, `PasswordSalt` and
`CreditCardApprovalCode`. The user's synthetic-data assertion is not independent
classification/security proof. No values or private mappings are published.

## Capabilities

### New Capabilities

- `bounded-bronze-silver`: Offline compilation and fixed validated-conformed
  DEV Silver behavior with separate bootstrap and validation boundaries.

### Modified Capabilities

None. SQL-to-Bronze versions and Bronze artifacts remain unchanged.

## Impact

The builder owns compiler/runtime/example software; the main integrator owns
CLI integration and final test totals. This change's documentation owner edits
only the new [guide](../../../docs/bounded-bronze-silver.md) and this change
directory. Exact emitted filenames, worker interfaces and evidence must come
from the builder, never guessed.

No new live discovery, schema creation, deployment/job, data write, permission
change, model call, hosted activation, Test/Prod, Gold or Teams implementation is
authorized. Compiled artifacts are neither deployed nor authorization, and this
slice is not live-ready or native-governed.
