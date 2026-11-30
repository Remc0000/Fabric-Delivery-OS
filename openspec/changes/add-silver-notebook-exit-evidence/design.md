## Context and scope

The fixed `run_silver(spark, configuration, batch_id)` API returns None only
after preflight, create-only writes and postwrite checks. SilverViolation is
re-raised; other platform exceptions become closed phase-specific violations.
Late failures can leave partial outputs. Cache cleanup is not rollback and its
ignored cleanup exceptions do not manufacture data success.

The fixed read-only `validate_silver` returns `_postwrite`'s actual closed
dictionary: event silver_postwrite_verified, integer selected table_count,
original_sql_fidelity unproven. Its errors raise; it has no None-success result.
Neither legacy API changes. Their runtime attachment, UUID4, cooperative time,
version/count/type/required/key/FK/bag-equality policies remain intact.

## Decisions

### Generated execution cell, not worker mutation

Keep the load's entire worker source bytes and the validator's existing
read-only source-line selection. Move the existing entrypoint invocation into
a final execution cell. Capture the supplied batch and selected table count
before that exact call. No wrappers replace/patch worker definitions, and no
source projections or effect guards are modified.

After actual return, require canonical UUID4 and integer selected count 1..10.
Load requires its exact legacy None return; missing functions, arbitrary return
types and exceptions cannot fall back to None-success. Validation requires
exact dictionary keys/types/values and matching selected count before retaining
the actual dictionary. This is fail-closed return checking, not normalizing data.

### Closed schema-1 evidence

Common exact fields: schema_version integer 1; status worker_returned or
validation_returned; stage load or validation; batch_id canonical UUID4 supplied
to the call; table_count integer 1..10; original_sql_fidelity unproven;
native_grant_claim boolean false.

Load adds only independent_validation_required boolean true. Validation adds
only validation_result with the actual three-field fixed validator dictionary.
No row counts, records, mappings, config, paths or error details are serialized.
Serialize sorted-key compact ASCII JSON with allow_nan=False, require <=1024
UTF-8 bytes and call notebookutils.notebook.exit exactly once.
The exit is outside any worker exception handler/finally block, so the helper's
termination behavior cannot be caught as a partial-write failure.

### Immutable revision and trust boundaries

Only newly compiled artifacts contain this interface. Old payloads, manifests,
receipts, private v1 and worker bytes remain unchanged. Compilation remains
offline and compiled-not-deployed. A new private release/controller and live
effects are explicitly outside this task.

An exit is data-plane evidence, not a native execution grant, human review,
cross-session batch freshness or source SQL/classification proof. Load is not
independent acceptance. A future trusted owner must separately submit/review
validation and bind exact immutable definitions, job IDs, batches and limits.

## Failure and recovery

Worker/validator failure yields no success exit and preserves existing partial
state. Wrong/missing/extra/coerced returns, binding failure, serialization or exit
helper error fail without retry or result substitution. Missing exit is not
proof of no effects. Existing reconciliation and new-human-recovery requirements
remain; no rollback/drop/adoption/replay is introduced.

## Verification

Execute the actual generated execution cell with synthetic function/module
mocks: call-before-exit, exact closed values/types, captured batch/count,
actual validator-result retention, selected count boundaries, unexpected return,
missing entrypoint, invalid binding, exceptions/partial preservation and helper
failure. Regress existing compiler/runtime behavior with live network/process
launches forbidden, compare exact worker bytes and read-only source selection,
validate this OpenSpec change strictly and check the scoped diff.
