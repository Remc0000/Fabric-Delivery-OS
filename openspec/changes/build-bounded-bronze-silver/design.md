## Context

This is a spec-first, separately authorized software continuation for all ten
existing pilot tables, not a new live pilot. The public framework is reusable;
private contracts, identifiers, mappings, counts, hashes, endpoints and records
stay outside it. The user's synthetic assertion does not establish security
classification. Prior Bronze acceptance does not authorize Silver effects.

## Decisions

### Closed schema 1, DEV only

The exact root fields are `schema_version`, `environment`, `workspace_id`,
`lakehouse_id`, `source_schema`, `target_schema`, `notebook_name`,
`max_runtime_seconds`, `tables`, `foreign_keys`. Require integer version 1,
`environment: dev`, canonical GUIDs, `source_schema` exactly `bronze` or `dbo`,
`target_schema: silver`
and positive runtime at most 1800 seconds. Reject unknown/duplicate fields,
booleans masquerading as integers and unsafe/ambiguous identifiers.
Main's subsequently authorized coupled correction permits preferred `bronze`
architecture with explicit `dbo` compatibility. Bind the supplied schema in
every quoted source read, head/version check, per-write check and independent
validator. Never infer, relocate or fall back between schemas; reject all other
source schemas and all targets other than `silver`.

Each table has exactly `source_table`, `target_table`, `source_version`,
`expected_rows`, `max_rows`, `columns`, `primary_key`. Source versions are
integers 0..2,147,483,647 and exact expected counts are nonnegative integers.
Require 1..10 tables, 1..1024 columns per table and at most 100 foreign keys.
Row ceilings are 1..10,000,000 and
cover the exact expected count. Complete ordered columns are exactly
`{name, spark_type, nullable}` with explicit supported types. Primary keys are
nonempty declared column lists. Preserve the complete original schema including
Bronze metadata; no implicit type coercion or missing-column repair.
`nullable` expresses actual required-value policy, not raw
`StructField.nullable` equality. Delta can widen nullable metadata without
introducing nulls. Compare exact names/types/order; enforce `nullable: false`
against actual source and target values. All primary-key fields require actual
nonnull values regardless of their nullable declaration.

Foreign-key entries are exactly
`{table, columns, referenced_table, referenced_columns}`. References resolve
against source table names, with referenced columns exactly the declared PK.
Check matching arity, order and compatible types. Do not infer SQL source
constraints or authoritative relationships from supplied declarations.

### Conformance is validation, not cleansing

Silver is an unchanged-data projection validated for ordered schema, types,
required values, exact row counts and declared keys. Null/duplicate primary
keys fail before writes. String/binary PK fields additionally reject blank/empty
values, and floating PK fields reject NaN/infinity; never repair these values.
String checks use a whitespace-only predicate without trimming data; binary
keys reject zero length. Other nonnullable fields reject null only.
Nullable FKs implement SQL `MATCH SIMPLE`: any null
component exempts that referencing row; fully nonnull keys must exist in the
referenced pinned frame. No arbitrary normalization, cast, fill, rename,
silent row filter or deduplication may convert failure into success.

All original columns remain, including the human-selected `PasswordHash`,
`PasswordSalt` and `CreditCardApprovalCode`. This choice does not publish values,
authenticate classification or alter RBAC. The builder confirms **no added
Silver lineage columns**; existing Bronze metadata is preserved unchanged.
The builder-reported public synthetic example retains three existing `_fdos`
metadata fields and explicitly selects `bronze`; no private schema inventory is
implied and no Silver metadata is added.
A fresh externally supplied UUID4 `fdos_batch_id` binds the attempt without
becoming a data column or approval. Cross-session uniqueness remains an
external operator gate.

### Pinned bounded reads and all-table preflight

Read source Delta at each declared version, never latest-version fallback.
Preflight the intended Lakehouse attachment, existing source/target schemas
and an existing but empty `silver` schema (`databaseExists`/`listTables`), then
validate every pinned frame and all
declared relationships before the first write. Enforce finite runtime/row
bounds; exceeding them fails, never truncates. Fixed per-table storage bounds
are 10 GiB and 100,000 files. Release cached frames on exit.
Do not render private samples or identifiers in diagnostics.

Version pinning is per table, not proof of a transactionally consistent
cross-table snapshot. Declared counts are supplied evidence, not a new discovery
step or proof of their provenance. Bronze-to-Silver equality cannot establish
original SQL-source count fidelity.
Source-head drift checks run before load, at the all-table pre-write barrier,
per write and at final verification. They do not close future races; external
exclusive operator coordination remains required.
At every check, latest source head must equal declared `source_version`; reads
use `versionAsOf` that pin. An unavailable pin or newer head fails, not a
fallback to a readable older snapshot. Independent validation enforces the same
rule. Single-writer/exclusive execution remains an external operator gate.

### Schema bootstrap is a separate frozen artifact

Export a separately reviewable schema-bootstrap artifact for later explicitly
approved Livy/operator action. It is inert at compile time, not worker-hidden
DDL. SQL is exactly ``CREATE SCHEMA `silver`;`` followed by a newline, without
`IF NOT EXISTS`. The plan requires `required_prior_state: absent`,
`accept_existing_schema: false` and `execution_enabled: false`, bound to the
private GUIDs/DEV/schema. Later action requires schema-enabled and absence
verification, separate operator authorization and a private receipt.
Transformation requires `silver` already present but empty. Bootstrap approval,
definition-deployment approval, transformation authority and independent
validation authority are distinct; none is implied by compiler success.

### Create-only effects with explicit partial failure

Write Delta targets only after all-table preflight, using create-only behavior
that refuses existing tables including race-time creation. No overwrite,
adoption, schema evolution, automatic retry, rollback or cleanup. Independent
target-validation notebooks compare actual targets to the frozen contract and
pinned sources without treating worker success as independent evidence. The independent read-only validator loads pinned
sources independently, verifies exact ordered names/types, actual required-value
policy, count/PK/FKs, target version 0 and `exceptAll` both directions across all columns
for bag equality without samples. Worker postwrite checks likewise independently
read targets. A zero expected count creates/checks an empty target, not a skip.
The builder confirms validation-notebook generation excludes `run_silver` via
AST source-line selection, leaving only the validator and read-only helpers,
with no `saveAsTable` mutating entrypoint even as a definition. Widened raw Delta
nullable metadata alone does not fail validation; actual required-value nulls
still fail. Following selected correction checks, main reports the final
post-correction combined regression passed 347 tests without skips, including
all 46 Silver cases. Private metadata-only CLI compilation also passed with
execution disabled and live unsupported; supplied PK/FK declarations remain
proposals, not authoritative source constraints. Main also reports 110 final
installed-wheel cases passed without skips outside the checkout in the actual
SDK environment (31 runtime core/SDK, 19 preflight, 14 operator, 46 Silver),
seven checked code files byte-identical to tested source and SDK/Spark-free
package import. Live Delta roundtrip semantics, authoritative source keys,
independent data classification and human acceptance remain unproven.

Multi-table creation is not atomic. Later failure leaves earlier writes and
possibly ambiguous effects. Stop and reconcile privately; recovery requires a
new human decision bound to actual state. Missing success is not proof of no
write. Finite local runtime is not guaranteed server-side cancellation or a
cloud invoice cap. Runtime enforcement is cooperative, not hard Spark cancellation.

### Offline compiler and honest evidence

API: `compile_bronze_silver(contract_path, output_directory)`.
CLI: `fabric-delivery compile-bronze-silver CONTRACT --output
NEW_PRIVATE_DIRECTORY`. The main agent integrates that fixed command.
The compiler returns `preflight.OfflineReport`, with ready meaning
`compiled_not_deployed`; `.to_json()` is safe closed JSON. The parser is
`BronzeSilverContract.from_json(text)`. The reported APIs are
`run_silver(spark, configuration, batch_id) -> None` and independent read-only
`validate_silver(spark, configuration, batch_id) -> closed dict`. Notebook
attachment checks use `notebookutils.runtime.context` IDs, not an invented
Lakehouse-name contract field.
Use closed sanitized JSON outcomes and new private output only; do not echo
contract values, paths or provider exception text. Reject existing output, and
publish a completion marker only after full export. Failed partial output is
not usable and cannot be adopted/retried automatically. Builder-reported export
uses absolute ordinary D: paths, exclusive directory/`xb` files with fsync and
hard-link final-manifest publication.

The frozen artifact names are `contract.json`, `silver.worker.py`,
`development.notebook.ipynb`, `development.create.json`,
`development.validation.notebook.ipynb`, `development.validation.create.json`,
`silver.bootstrap.plan.json`, `silver.bootstrap.sql`, and `release.json`.
The final manifest binds exact bytes with flat `files` entries `{path, digest}`
using SHA-256. Actual private artifacts and their hashes are never published.
Manifest output metadata includes
`metadata_basis: supplied_proposal_not_live_verified`; the input schema is
unchanged.

Compilation contacts no cloud, Fabric, source, model or credentials; it deploys
nothing and creates no grant. Storage privacy is an operator prerequisite, not
proven Windows ACL protection. Synthetic compiler/runtime doubles cannot prove
Fabric compatibility, live identity, classification, governance or acceptance.
Filenames/worker entrypoints above are supplied builder interface confirmation,
not completed implementation-test evidence. Tests are recorded only after
their owner supplies them; final integrated totals belong to the main agent.

## Alternatives

Automatic schema creation hides an administrative effect. Latest-version reads
make reviewable input drift. Deduplication or casting conceals nonconformance.
Table-by-table validation allows preventable partial writes. Overwrite/adoption
and automatic retries obscure effects and violate the new-target boundary.
All are rejected.

## Remaining gates

No new live discovery, DDL, notebook deployment/job, data write, identity/
permission change, hosted activation, model use, Test/Prod, Gold or Teams
implementation. Exact private versions/counts/mappings and complete artifacts
need separate human review before later bootstrap, transform or validation.
Independent live verification, native governance and human PR acceptance remain
unproven. See [tasks](tasks.md) and the
[guide](../../../docs/bounded-bronze-silver.md).
