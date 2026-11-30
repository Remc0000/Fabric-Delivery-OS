# Bounded Bronze-to-Silver

## Scope and status

The human explicitly authorized **design, software and local tests** on
2026-11-29 for all ten existing pilot tables in the same schema-enabled DEV
Lakehouse, from the explicitly declared `bronze` or `dbo` source schema into a
new `silver` schema. `bronze` is the preferred layered architecture; `dbo` is
explicit compatibility, not an inferred fallback. Bronze stays unchanged. This
public guide contains no private table mappings, identifiers, counts, hashes,
endpoints or records. Contract values and compiled releases belong in private,
operator-managed storage, never this repository or public logs.

This is **validated-conformed Silver**, not a cleansing engine: preserve every
original column, its order, type and values, including existing Bronze metadata.
The human explicitly selected preservation of `PasswordHash`, `PasswordSalt`
and `CreditCardApprovalCode`. The user's synthetic-data assertion is not
independent classification or security proof, and preserving these names does
not authorize publishing their values or relaxing access controls.

No arbitrary normalization, casts, filling, renaming, silent filtering or
deduplication is allowed. Nonconforming input fails rather than becoming a
silently altered Silver table. The slice is neither live-ready nor
native-governed; compilation does not authorize any Fabric effect.

The owner accepted this bounded software by squash-merging
[PR #24](https://github.com/Remc0000/Fabric-Delivery-OS/pull/24) on 2026-11-29.
That implementation review does not authorize live Silver operations.

## Offline interface

The fixed integration interface is:

```text
fabric-delivery compile-bronze-silver CONTRACT --output NEW_PRIVATE_DIRECTORY
```

The compiler API is
`compile_bronze_silver(contract_path, output_directory)`.
It returns an `OfflineReport`: ready means `compiled_not_deployed`, and
`.to_json()` is the safe closed status representation. Parsing uses
`BronzeSilverContract.from_json(text)`.
Main confirms CLI/export integration with closed report exit codes 0 (compiled)
and 2 (failure), two focused operator cases and no activation path.
It reads a supplied local contract and compiles into a new private directory;
it does not discover sources, call Fabric, deploy or execute notebooks, create
schemas, mutate data, authenticate an operator or issue grants. CLI status is
sanitized closed JSON, not an echo of private inputs or raw exceptions.

Existing output is refused, not overwritten or adopted. A failed partial
export is not a complete release; no automatic cleanup/retry is supplied.
Filesystem modes alone do not prove Windows ACL protection. The trusted
operator remains responsible for private storage and later authorization.

## Frozen schema-1 contract

Unknown and duplicate JSON fields are rejected. The exact top-level keys are:

| Key | Meaning |
| --- | --- |
| `schema_version` | Integer `1`, without boolean coercion. |
| `environment` | Exactly `dev`; no Test/Prod or promotion fallback. |
| `workspace_id`, `lakehouse_id` | Canonical GUIDs for the same approved DEV Lakehouse attachment; actual values stay private. |
| `source_schema`, `target_schema` | Source exactly `bronze` or `dbo`; target exactly `silver`. |
| `notebook_name` | Explicit safe notebook name, not an execution decision. |
| `max_runtime_seconds` | Positive integer, at most 1800; a local work bound, not a cloud cost or server-cancellation guarantee. |
| `tables` | Explicit bounded list; the private pilot proposal covers all ten authorized tables without publishing mappings here. |
| `foreign_keys` | Explicit list of declared relationships; an empty list asserts none, not discovery of source constraints. |

The declared limits are 1..10 tables, 1..1024 columns per table and at most
100 foreign keys. Each table has exactly `source_table`, `target_table`, `source_version`,
`expected_rows`, `max_rows`, `columns`, and `primary_key`.
`source_version` is an integer Delta version from 0 through 2,147,483,647. `expected_rows` is an
exact nonnegative integer and must fit `max_rows`; `max_rows` is an integer from
1 through 10,000,000. Integer fields do not accept booleans.

`columns` is the complete ordered schema, each entry exactly
`{name, spark_type, nullable}`. Types are supported explicit Spark types;
unsupported types fail, never trigger inference or conversion.
`nullable` is a required-values policy, not an exact comparison to raw Spark
`StructField.nullable` metadata. Delta may widen that metadata to `true` without
introducing null values. Exact column names/types/order must still match;
`nullable: false` rejects actual nulls in both source and target, and every
primary-key field rejects actual nulls regardless of its nullable declaration.
`primary_key` is a nonempty list of declared column names.
Ambiguous/duplicate mappings or names, missing key columns and unsafe identifiers
fail closed. The private contract must include Bronze metadata columns too.

Each foreign key is exactly
`{table, columns, referenced_table, referenced_columns}`. Both table references
use `source_table` values, not target names. Referenced columns equal the
referenced table's declared primary key, with matching order and compatible
types. These are validation declarations, **not inferred authoritative SQL
source constraints**.

**No Silver lineage columns are added.** Existing Bronze metadata remains
unchanged. A fresh externally supplied UUID4 `fdos_batch_id` binds each
transform/validation attempt, not a data column or execution grant. Cross-session
batch uniqueness is an external operator gate.
The builder-reported public synthetic example uses `source_schema: bronze` and
retains three existing `_fdos` metadata fields; this is not a statement about
private table schemas. No new Silver metadata is introduced.

The source schema is explicit and bound throughout quoted source reads,
head/version checks, per-write checks and read-only validation. Neither worker
infers, relocates or automatically falls back between `bronze` and `dbo`.
Other source schemas and any target other than `silver` are rejected.

### Frozen emitted artifacts

The builder reports these exact release filenames:

- `contract.json`: private frozen input.
- `silver.worker.py`: fixed worker and independent validator source.
- `development.notebook.ipynb`, `development.create.json`: transform definition
  and create payload.
- `development.validation.notebook.ipynb`,
  `development.validation.create.json`: independent read-only validation definition
  and create payload. The validation notebook excludes `run_silver` through
  AST source-line selection and contains no mutating `saveAsTable` entrypoint,
  including as an inert definition.
- `silver.bootstrap.plan.json`, `silver.bootstrap.sql`: separate frozen bootstrap
  plan and SQL for later approved Livy/operator action.
- `release.json`: completion manifest, with flat `files` entries `{path, digest}`
  binding exact file bytes using SHA-256 and
  `metadata_basis: supplied_proposal_not_live_verified`. This is output metadata,
  not another input contract field.

Export uses an exclusive directory, exclusive `xb` file creation/fsync and
hard-link publication of the final manifest. Failed releases are never adopted.
The compiler requires absolute ordinary D: local paths; Windows private ACLs
remain a caller prerequisite. None of these files is uploaded or deployed.

The reported worker API is `run_silver(spark, configuration, batch_id) -> None`;
the independent read-only API is
`validate_silver(spark, configuration, batch_id) -> closed dict`.
Attachment checks use `notebookutils.runtime.context` IDs; the contract carries
no Lakehouse name.

### Newly generated notebook exit evidence

The separately selected 2026-11-29 **public software** continuation adds an
explicit `notebookutils.notebook.exit` interface to newly generated notebooks.
This source change requires human review before any resulting live effect.
It changes neither legacy worker API nor data/value, runtime/Lakehouse,
create-only, deadline or independent-validation policy.

The load notebook retains the entire fixed worker source; the validation
notebook retains its existing read-only source-line selection. A separate final
`execution` cell captures the supplied batch and selected table count, invokes
exactly one fixed entrypoint, checks its actual return, then serializes and exits.
The helper is outside the worker's exception handler: NotebookUtils exit
control flow is not misclassified as a worker failure.

The exit is compact sorted-key ASCII JSON, at most **1024 UTF-8 bytes**, with
nonfinite JSON forbidden. Both stages have exactly these common fields:

| Key | Exact contract |
| --- | --- |
| `schema_version` | Integer `1`. |
| `status` | `worker_returned` for load; `validation_returned` for validation. |
| `stage` | `load` or `validation`, fixed by the generated notebook. |
| `batch_id` | The canonical UUID4 string supplied to that actual fixed call, not a grant or a freshness proof. |
| `table_count` | Integer 1..10: number of selected tables, **not row counts**. |
| `original_sql_fidelity` | Exactly `unproven`. |
| `native_grant_claim` | Exactly boolean `false`. |

The **load** envelope adds only `independent_validation_required: true`.
It is emitted only after the exact `run_silver` call returns its legacy `None`.
This means **the fixed worker returned**, not independent acceptance; its
internal postwrite checks cannot replace the separately run validator.
There is no missing-entrypoint/result default, generic None-success fallback,
exception-to-success conversion, retry, or finally-based exit.

The **validation** envelope instead adds only `validation_result`: the actual
unchanged dictionary returned by `validate_silver`, with exactly
`event: silver_postwrite_verified`, integer `table_count` equal to the captured
selected count, and `original_sql_fidelity: unproven`.
Missing, extra, mistyped, coerced or conflicting returned fields fail without
an exit. The actual dictionary is retained, not replaced by a manufactured
Passed/status constant. It describes the fixed validator's checks against
pinned Bronze, not original SQL fidelity or authenticated execution provenance.

There are no rows, mappings, configuration, paths or error strings in either
closed exit. Fixed worker/validator errors propagate before serialization and
emit **no success exit**, including partial-write failures. An unexpected return
or exit-helper failure also stops without retry/cleanup. Preserve partial or
ambiguous outputs; lack of an exit is not proof that no write occurred.
Source semantics/classification and SQL fidelity remain unverified/unproven.

Only a **new** release compiled from separately reviewed source has this
interface and new notebook/payload hashes. Existing frozen releases, receipts
and manifests are not edited, re-signed, relabeled or retrospectively endowed
with exits. The old private v1 continuation remains blocked and unchanged.
Job Completed status, prints and this public software test evidence are not
substitutes for a private stage/batch/job/definition-bound exit review.
No new private release/controller or live stage is selected by this change.

Current bounded verification: **60 cases passed, zero failures/errors/skips**
on the controlled D: portable Python **3.14.10**: 58 compiler/runtime Silver
cases plus two selected Silver CLI cases. Generated execution cells were actually
executed with synthetic function/module mocks; full generated notebooks also
ran against the existing synthetic Spark fixture. Socket/network and child-process
launches were forbidden. Tests cover exact exits, actual validator-result
retention, call/batch/count binding, unexpected returns, exceptions/partial
preservation, serialization/byte bounds and helper termination/failure.
The initial run identified the existing fixture's missing NotebookUtils exit
mock; updating that test fixture required no production-worker change.
Strict noninteractive validation of the new OpenSpec change and scoped diff
checks passed. These are not live Fabric, installed-wheel or human-review proof.

## Planned execution boundary

1. **Separate bootstrap:** a frozen schema-bootstrap artifact is reviewed for
   later explicitly approved Livy/operator action. Compilation does not run it.
   SQL is exactly ``CREATE SCHEMA `silver`;`` followed by a newline, without
   `IF NOT EXISTS`. The plan requires absent prior schema, refuses adoption and
   has `execution_enabled: false`. Later action requires schema-enabled/absence
   verification, separate operator authority and a private receipt.
   The transform worker requires the target schema already to exist; it never
   hides schema DDL in its startup path.
2. **All-table preflight:** confirm the intended attachment and existing schemas,
   and require `silver` present but empty (`databaseExists`/`listTables`).
   Refuse existing selected targets, including creation races. Read each declared
   Delta source at its pinned version, enforce finite row/runtime limits and
   exact declared counts, ordered names/types, required values and keys.
   Fixed per-table storage bounds are at most 10 GiB and 100,000 files.
3. **Declared relationships:** null or duplicate primary keys fail before any
   writes. Foreign keys use nullable SQL `MATCH SIMPLE`: a composite referencing
   row with any null component is exempt; every fully nonnull key must match
   the referenced pinned frame. Do not infer relationships from similar names.
   String/binary primary keys reject blank/empty values; floating primary keys
   reject NaN/infinity. These fail rather than normalize values.
   String checks reject empty/whitespace-only values without trimming them;
   other nonnullable fields reject null only, not arbitrary content.
4. **Create only:** only after every table and relationship passes preflight,
   write new Delta targets. No overwrite, adoption, schema evolution,
   normalization, deduplication, retry or rollback is supplied.
5. **Independent validation:** separately generated target-validation notebooks
   recheck actual targets against the frozen contract and source snapshots.
   They read source snapshots independently and require target version 0, full
   ordered names/types, required-value policy, counts, PK/FKs and `exceptAll` in both
   directions across all columns (bag equality). No row samples are emitted.
   The worker also performs postwrite checks through independent target reads.
   Worker completion alone is not independent validation evidence or approval.

An explicit zero expected count creates and validates an empty target rather
than skipping that table. Source-head drift checks occur before load, at the
all-table pre-write barrier, per write and during final verification.
Latest source head must equal the declared `source_version` at each check;
reads still use that explicit `versionAsOf` pin. Missing pins or a newer latest
head fail; an old snapshot is not accepted merely because it remains readable.
Independent validation enforces the same head-equals-pin rule.
These checks do not eliminate later races; exclusive operator coordination is
a separate prerequisite, not proof of atomicity.

Pinned versions stabilize each source table individually; they do not establish
one cross-table transactionally consistent source snapshot. Exact Bronze/Silver
row equality does **not** prove original SQL-source count fidelity.

Multi-table writes are not atomic. A late failure can leave confirmed or
ambiguous partial Silver state. Stop, privately reconcile actual effects, and
obtain a **new human recovery decision**. Never automatically delete, adopt,
overwrite or rerun targets, even if a job reports failure. Missing completion
is not proof that no write happened.
Deadline enforcement is cooperative; it is not hard Spark cancellation.
Checkpoints surround count, required-value, PK, FK and equality scalar actions;
an individual Spark action can outlast a checkpoint.

## Independent gates and evidence

The following remain unapproved/unproven here: new live discovery, schema DDL,
notebook deployment or jobs, data writes, credentials/permission changes,
hosted activation, model use, Gold, Test/Prod and Teams implementation.
Exact private source versions/counts, target baseline, complete artifact bytes,
operator identity, finite limits and separate bootstrap/transform/validation
scope must be reviewed before any later live action.

The following owner-supplied combined/wheel totals are historical accepted
PR #24 evidence, **not** reruns of the new exit generator or a new installed
wheel. Current exit-interface evidence is the focused 60-case check above.

Local compilation and synthetic tests are software evidence only. Actual
Fabric schema/Delta compatibility, identity/rights, cancellation, live target
validation, private classification and independent human PR acceptance remain
separate gates. Main reports the **final post-correction combined regression:
347 passed, zero skips**, including all **46 Silver cases**, runtime/preflight,
14 operator cases and retained baseline coverage. Focused totals are subsets,
not additional cases to sum. Earlier 42/343 passes and selected correction
checks are historical evidence; the final combined run supersedes their
incomplete coverage of that historical accepted revision.

Main also actually invoked the offline module CLI against a private historical
metadata proposal using `bronze`, all authorized original columns and existing
Bronze metadata, supplied snapshot/count pins and explicitly **proposed** PK/FK
review declarations. Private compilation passed with a closed ready
`compiled_not_deployed` report, `execution_enabled: false` and live unsupported.
This was local metadata-only compilation: no cloud or data reads, no real-data/
Spark validation, no authoritative source-constraint proof and no execution
approval. Private identifiers, mappings, counts and hashes remain undisclosed.

Main also reports **110 final installed-wheel cases passed, zero skips,
outside the checkout in the actual SDK environment**: 31 runtime core/SDK,
19 preflight, 14 operator and 46 Silver. Seven checked code files, including
Silver/compiler/operator code, were byte-identical between tested source and
wheel contents. Package import remained SDK/Spark-free. These are separate
installed-package checks, not additional combined-regression cases to sum.

These are supplied owner results, not independent documentation-owner
execution. Actual Delta roundtrip behavior, authoritative source keys,
independent synthetic-data classification, human acceptance and all live gates
remain unproven. PK/FK declarations remain proposals for human review.

See the [change proposal](../openspec/changes/build-bounded-bronze-silver/proposal.md),
[design](../openspec/changes/build-bounded-bronze-silver/design.md),
[verification tasks](../openspec/changes/build-bounded-bronze-silver/tasks.md),
[new exit-interface change](../openspec/changes/add-silver-notebook-exit-evidence/proposal.md),
[SQL-to-Bronze guide](sql-bronze-module.md), and
[prior manual pilot boundary](manual-owner-local-dev-pilot.md).
