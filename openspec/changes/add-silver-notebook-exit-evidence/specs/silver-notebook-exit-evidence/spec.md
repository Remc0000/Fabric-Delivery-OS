## ADDED Requirements

### Requirement: Newly generated notebooks expose only fixed successful returns
The generator SHALL emit a final execution cell that captures the supplied
batch and selected table count, invokes exactly one existing fixed load or
independent-validator entrypoint, and calls notebookutils.notebook.exit only
after that call returns successfully and its exact return contract passes.
The load SHALL require the existing run_silver None return, not a generic
missing-result/None-success fallback. The validator SHALL require and retain
its actual exact typed result. No exception/finally handler SHALL manufacture
success or catch the exit helper as a worker error.
Worker source bytes, legacy APIs, projections, value policies, create-only
guards, runtime/Lakehouse checks and read-only validation selection SHALL remain
unchanged.

#### Scenario: The fixed load returns normally
- **WHEN** the actual run_silver call returns its legacy None after its existing checks
- **THEN** the generated execution cell emits worker-returned evidence once
- **AND** it explicitly requires separately run independent validation

#### Scenario: Executor or validator fails after partial effects
- **WHEN** the fixed call raises, including partial-write or postwrite failure
- **THEN** no success exit is serialized or invoked
- **AND** no partial output is deleted, adopted, overwritten or retried

#### Scenario: The entrypoint or result is unavailable
- **WHEN** an entrypoint is missing or its actual return violates the fixed contract
- **THEN** the wrapper fails without defaulting missing output to None or a success constant

### Requirement: Exit envelopes are closed bounded stage and batch evidence
Both envelopes SHALL contain exactly common fields schema_version integer 1,
status worker_returned for load or validation_returned for validation, stage
load or validation respectively, canonical UUID4 batch_id supplied to the call,
integer table_count 1..10 for selected tables, original_sql_fidelity unproven
and native_grant_claim boolean false.
The load SHALL add only independent_validation_required boolean true.
The validator SHALL add only validation_result retaining the actual dictionary,
with exactly event silver_postwrite_verified, integer table_count equal to the
captured selected count and original_sql_fidelity unproven. Unknown/missing/
coerced/mistyped/conflicting returned fields SHALL fail without exit.
Serialization SHALL use compact sorted-key ASCII JSON, forbid nonfinite values
and enforce at most 1024 UTF-8 bytes. Rows, row counts, mappings, config, paths
and error details MUST NOT be included.

#### Scenario: Notebook globals change after entrypoint invocation
- **WHEN** a synthetic callback changes the notebook batch or configuration globals while returning
- **THEN** emitted stage evidence remains bound to the captured batch and selected count supplied to that call

#### Scenario: The independent validator returns its fixed result
- **WHEN** the actual validator dictionary passes exact keys/types/values/count checks
- **THEN** the exit retains that actual result with validation stage/batch binding
- **AND** no manufactured Passed result replaces it

#### Scenario: Validation result claims different evidence
- **WHEN** it has an extra error field, missing key, wrong event/count/fidelity or boolean/coerced count
- **THEN** no exit is emitted and no fields are silently discarded or normalized

#### Scenario: Exit helper fails
- **WHEN** serialization or the notebook exit helper fails after worker return
- **THEN** the wrapper does not retry, rerun the worker or infer delivered success
- **AND** missing exit is not claimed as proof that no effect occurred

### Requirement: New exit evidence neither rewrites history nor creates authority
Only a NEW compiled release from separately reviewed source SHALL receive new
notebook/payload hashes for this interface. Existing frozen releases, receipts,
manifests and private v1 MUST NOT be edited, re-signed, relabeled or inferred to
have exits. Compilation and synthetic tests SHALL remain offline-only and
compiled-not-deployed. Load return SHALL NOT constitute independent acceptance;
Completed status/prints SHALL NOT substitute for bound exit evidence.
Human review, independent validation submission/review and private live
context/budget/identity/definition/job/batch checks SHALL remain separate.
Source semantics/classification and original SQL fidelity MUST NOT be claimed
proved; this interface SHALL issue no native grant or enable any live stage.

#### Scenario: Existing frozen notebooks lack an exit
- **WHEN** a caller has an old immutable release without the new interface
- **THEN** it remains unchanged and its missing-exit blocker is not cleared by this source change

#### Scenario: Public software tests pass
- **WHEN** generated-wrapper and regression tests pass with synthetic mocks
- **THEN** this is bounded software evidence only, not live execution or human acceptance
- **AND** no new private controller/release or cloud stage is selected
