## Purpose

Compile bounded, reviewable DEV Bronze-to-Silver artifacts without changing
Bronze or confusing software validation with live authority.

## ADDED Requirements

### Requirement: Contracts freeze an exact bounded DEV-only input
The compiler SHALL accept only closed schema-1 JSON with exact root keys
`schema_version`, `environment`, `workspace_id`, `lakehouse_id`, `source_schema`,
`target_schema`, `notebook_name`, `max_runtime_seconds`, `tables`, `foreign_keys`.
It SHALL require version 1, environment `dev`, canonical GUIDs, source exactly
`bronze` or `dbo`,
target `silver`, safe identifiers and positive integer runtime at most 1800.
Unknown/duplicate fields, ambiguous mappings and integer booleans SHALL fail.
Each table SHALL contain exactly `source_table`, `target_table`,
`source_version`, `expected_rows`, `max_rows`, `columns`, `primary_key`, with
integer source version 0..2,147,483,647, nonnegative exact count, row ceiling 1..10,000,000
covering that count, ordered `{name, spark_type, nullable}` columns and a
nonempty declared primary key. Foreign keys SHALL contain exactly `table`,
`columns`, `referenced_table`, `referenced_columns`; references SHALL use source
table names and referenced columns SHALL equal the declared primary key.
Contracts SHALL allow 1..10 tables, 1..1024 columns per table and at most 100 FKs.
`bronze` SHALL be the preferred layered architecture and `dbo` explicit
compatibility. Worker source reads, head/version checks, per-write checks and
independent validation SHALL bind the supplied source schema. Neither worker
SHALL infer, relocate or automatically fall back between schemas.

#### Scenario: Input attempts a later environment or unfrozen behavior
- **WHEN** a contract supplies Test/Prod, an unknown option, duplicate field or invalid limit
- **THEN** compilation fails without echoing private input or enabling work

#### Scenario: The source schema is explicitly selected
- **WHEN** a contract selects `bronze` or compatibility `dbo`
- **THEN** quoted source reads and head/version checks in worker and read-only validation bind that exact schema
- **AND** any other source schema or target other than `silver` is rejected without fallback

### Requirement: Silver preserves original data and validates conformance
The worker SHALL preserve all original columns, order, supported types and
values including Bronze metadata and human-selected sensitive-looking column
names. It MUST NOT arbitrarily normalize, cast, fill, rename, silently filter
rows or deduplicate. Required-value/schema/type/order/count failures SHALL
refuse work rather than repair input. This version SHALL add no Silver lineage
columns or replace existing Bronze metadata. The user's synthetic-data
assertion SHALL NOT be represented as independent classification/security proof.

#### Scenario: A column or required value violates the declared schema
- **WHEN** a pinned input disagrees with the ordered declaration or contains a required null
- **THEN** all-table preflight fails before target writes
- **AND** no cast, fill, rename, sample publication or silent row deletion occurs

### Requirement: Declared keys are checked before any table writes
The worker SHALL reject null or duplicate declared primary keys before any
writes. String/binary primary keys SHALL reject blank/empty values; floating
primary keys SHALL reject NaN/infinity, without normalization.
Foreign-key declarations SHALL have compatible arity/order/types and
implement nullable SQL MATCH SIMPLE: any null referencing component exempts
that row, while every fully nonnull referencing tuple SHALL match the declared
referenced primary key. Declarations MUST NOT be inferred or presented as
authoritative source SQL constraints.

#### Scenario: A later table has a duplicate primary key
- **WHEN** any selected table fails declared primary-key validation
- **THEN** no selected Silver table is written

#### Scenario: A composite foreign key contains a null component
- **WHEN** a referencing tuple contains any null component
- **THEN** MATCH SIMPLE exempts that tuple without dropping or filling it
- **AND** fully nonnull orphan tuples still fail before writes

### Requirement: All-table preflight uses bounded pinned Delta inputs
The worker SHALL require the intended existing schema-enabled DEV Lakehouse
attachment, existing source schema and an existing but empty target schema,
with absence of every selected target. It SHALL
read each source at its declared Delta version and validate all tables and
relationships before the first write, with finite row/runtime limits and exact
expected counts. Fixed per-table storage limits SHALL be 10 GiB and 100,000
files. Cooperative deadline checks MUST NOT be described as hard Spark
cancellation. It MUST NOT fall back to latest, truncate over-limit input or
claim per-table pins establish cross-table transactional consistency. Cached
frames SHALL be released on exit. Bronze/Silver count equality MUST NOT be
claimed as independent original SQL-source count fidelity.
Source-head drift SHALL be checked before load, at the all-table pre-write
barrier, per write and at final verification; these checks SHALL NOT be claimed
to eliminate future races or replace exclusive operator coordination.
Each check SHALL require latest source head equal declared `source_version`,
while reading `versionAsOf` the explicit pin. Unavailable pins or newer heads
SHALL fail; independent validation SHALL enforce the same rule.

#### Scenario: One source exceeds its declared maximum or exact expected count
- **WHEN** a pinned source violates either bound
- **THEN** preflight fails before any target write without truncation
- **AND** private mappings, counts and records are not printed

### Requirement: Schema bootstrap is separate from the transformation worker
The compiler SHALL emit a separately frozen reviewable bootstrap artifact for
later approved Livy/operator schema creation. Compilation MUST NOT execute
DDL. The transform worker SHALL require the target schema to exist and MUST
NOT automatically create it. Bootstrap, deployment, transform and independent
validation approvals SHALL remain separate.
Bootstrap SQL SHALL be exactly ``CREATE SCHEMA `silver`;`` followed by a
newline, without `IF NOT EXISTS`; its plan SHALL require absent prior state,
refuse existing-schema adoption and retain `execution_enabled: false`. Later
action SHALL require separate operator authorization, schema-enabled/absence
verification and a private receipt.

#### Scenario: The target schema does not exist
- **WHEN** the transform worker preflights its attachment
- **THEN** it refuses rather than executing hidden schema DDL
- **AND** the inert bootstrap artifact is not treated as authorization

### Requirement: Target effects are create-only and not multi-table atomic
Only after complete all-table preflight SHALL the worker create new Delta
targets, refusing existing or race-created targets. It MUST NOT overwrite,
adopt, evolve schemas, retry, roll back or automatically clean up partial
state. Independent target-validation notebooks SHALL validate actual targets
against the frozen contract and pinned sources without treating worker success
as independent validation. Partial or ambiguous effects SHALL require private
reconciliation and a new human recovery decision.
Independent validation SHALL read pinned source snapshots independently, check
target version 0, exact ordered names/types, actual required-value policy, counts, PK/FKs and
bidirectional `exceptAll` bag equality across every column without row samples.
Worker postwrite verification SHALL independently read targets. A declared zero
count SHALL create and verify an empty target, not skip that table.
The independent validation notebook SHALL exclude the mutating `run_silver`
definition and `saveAsTable` entrypoint; it SHALL contain only read-only
validation/helpers. Declared `nullable` SHALL express actual required-value
policy, not exact raw `StructField.nullable` metadata equality. Widened Delta
nullable metadata alone SHALL NOT fail validation; `nullable: false` SHALL
reject actual source and target nulls, and PK values SHALL remain nonnull
regardless of that declaration. Actual required-value failure SHALL fail closed
and MUST NOT be represented as live Delta roundtrip proof.
The worker/validator SHALL require a fresh externally supplied UUID4
`fdos_batch_id`, not a lineage column or grant; cross-session uniqueness SHALL
remain an explicit operator prerequisite.

#### Scenario: A later target write fails after an earlier creation
- **WHEN** execution ends with partial or ambiguous effects
- **THEN** earlier tables are not deleted, adopted, overwritten or retried
- **AND** missing completion is not represented as proof of no write

#### Scenario: Delta widens metadata without introducing null values
- **WHEN** exact names/types/order match and actual rows satisfy declared required values but raw nullable metadata is wider
- **THEN** source and target validation accept that metadata without modifying data
- **AND** an actual null in a declared nonnullable column still fails source preflight or target validation

### Requirement: Offline compilation creates no live authority
The API SHALL be `compile_bronze_silver(contract_path, output_directory)` and
the fixed CLI SHALL be `fabric-delivery compile-bronze-silver CONTRACT --output
NEW_PRIVATE_DIRECTORY`. Export SHALL use only a new private directory, refuse
overwrite/adoption, mark completion only after full export and return sanitized
closed JSON without private values or raw exception text. It MUST NOT discover,
contact cloud/Fabric/source/model services, acquire credentials, deploy,
execute, grant permissions or mutate data. Software tests SHALL NOT be claimed
as live-ready, native-governed, classification, live validation or human PR
acceptance proof.
The compiler SHALL return `OfflineReport` with safe `.to_json()` and ready
meaning `compiled_not_deployed`. It SHALL emit `contract.json`,
`silver.worker.py`, `development.notebook.ipynb`, `development.create.json`,
`development.validation.notebook.ipynb`, `development.validation.create.json`,
`silver.bootstrap.plan.json`, `silver.bootstrap.sql` and final `release.json`.
The manifest SHALL bind exact file bytes with flat `{path, digest}` file entries
using SHA-256; actual private hashes MUST NOT be publicly logged.

#### Scenario: An operator compiles a valid supplied contract locally
- **WHEN** complete artifacts are exported successfully
- **THEN** they remain compiled-not-deployed and unauthorized for live execution
- **AND** bootstrap, jobs/data writes, independent validation and human acceptance retain separate gates
