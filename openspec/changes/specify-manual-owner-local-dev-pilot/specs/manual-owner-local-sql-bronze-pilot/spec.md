## ADDED Requirements

### Requirement: Manual pilot scope is separate from the governance runtime
The manual owner-local pilot SHALL use a separately authorized private Dev-only
version-2 release and already provisioned private workspace/Lakehouse.
It SHALL retain the user's selection of 10 SalesLT tables and all 92 columns
as synthetic demo data. It MUST NOT infer Test/Prod targets, promotion authority,
native GitHub grants, hosted Delivery-OS agents or automated approvals from
compiler success, human software merge, owner execution or portal sharing.
Version-1 three-stage compiler requirements SHALL remain unchanged.

#### Scenario: Offline checks and a human software merge succeed
- **WHEN** the compiler and private offline builders pass checks
- **THEN** the release is still not live source/load or hosted governance proof
- **AND** the manual pilot requires its own exact private authorization and verification

#### Scenario: A later-stage run is requested
- **WHEN** a caller attempts Test/Prod execution or promotion from this Dev-only release
- **THEN** the request is refused rather than fabricating targets or reusing approval

### Requirement: Dedicated source access has two independent gates
The owner SHALL run the notebook manually and obtain the dedicated SQL-reader
credential through Key Vault, with protected secret validity no longer than
24 hours. SQL authentication SHALL use only that dedicated reader, never owner
or default authentication fallback. The reader MUST have exact Fabric
SQLDatabase item Read PLUS a contained external SQL user with SID based on its
client GUID and SELECT on exactly the selected objects. Source workspace-wide
Viewer/ReadData MUST NOT substitute for these rights. Where exact sharing write
support has not been found in the supported public API, the authorized operator
SHALL use the portal and verify access, not invent an internal API.

#### Scenario: SQL grants are correct but item access is missing
- **WHEN** the SID and selected-object SELECT grants are verified but exact item Read is absent
- **THEN** execution pauses without broadening rights or falling back to the owner's SQL identity

#### Scenario: The user reports portal Share/Read completion
- **WHEN** Share/Read is reported granted after a previous authentication failure
- **THEN** effective authentication and metadata access still require the separately authorized diagnostic
- **AND** portal sharing is not a native GitHub execution grant

### Requirement: Exact live metadata is a mandatory pre-ingestion gate
TOP(0) exact-column live metadata preflight SHALL succeed for every selected
object before ingestion. SQL nullability SHALL be preserved and types SHALL
be validated strictly. Only the three approved integer columns RevisionNumber,
Status and OrderQty MAY use actual runtime metadata for an int/smallint-only
adjustment; casts and other inferred coercions MUST NOT be used. Changes SHALL
be bound to a new reviewed private candidate, leaving first-run artifacts
immutable. Diagnostics SHALL use phase-specific safe errors without broad
catch-all handling or secret/source-record logging.

#### Scenario: A column has an unexpected type or nullability
- **WHEN** live metadata differs outside the narrowly approved integer adjustment
- **THEN** preflight fails and no Bronze load starts

#### Scenario: An approved integer column differs between int and smallint
- **WHEN** actual runtime metadata establishes that exact allowed difference
- **THEN** a reviewed new private candidate may preserve the actual type without casts
- **AND** the entire exact-column metadata gate must still succeed before ingestion

### Requirement: Pilot jobs and writes remain bounded and create-only
The pilot SHALL enforce a 10,000,000-row cap per table, 120-second query timeout
and 30-minute per-job deadline including queue time. Over-cap reads SHALL fail,
not truncate. Writes SHALL be create-only with no overwrite, automatic job retry
or rollback. Failed/expired/cancelled metadata jobs SHALL block ingestion.
Partial or ambiguous load effects SHALL be reconciled privately and recovery
SHALL require separate human authorization. These operator obligations MUST
NOT be represented as a shipped hosted watchdog or new global compiler limits.

#### Scenario: A metadata job fails or exhausts its queue-inclusive deadline
- **WHEN** a metadata-only job fails, is cancelled or reaches the 30-minute deadline
- **THEN** ingestion remains blocked and no automatic replacement job is submitted

#### Scenario: A load exceeds the cap or encounters an existing target
- **WHEN** a selected read exceeds 10,000,000 rows or a create-only target already exists
- **THEN** execution fails without truncation or overwrite
- **AND** any earlier commits remain for private reconciliation, not automatic rollback

### Requirement: API polling does not trust arbitrary Location origins
Token-bearing operations SHALL use documented public operation/job endpoints
derived from authenticated operation/job IDs. An API 202 regional Location
SHALL NOT cause bearer tokens to be forwarded to arbitrary origins.
Unverifiable IDs or unsupported routing SHALL pause the operation.

#### Scenario: A 202 response supplies a regional Location host
- **WHEN** a response provides a Location outside the documented public endpoint origin
- **THEN** the operator uses the authenticated IDs with supported documented endpoints or pauses
- **AND** no token is forwarded to the arbitrary Location origin

### Requirement: Public status is sanitized and evidence-qualified
Private contracts, releases, artifacts, receipts, logs, secrets and real
installation/identity mappings SHALL remain outside the public repository.
Public files SHALL omit real IDs/names/endpoints, secret-version URLs, identity
numbers and private exception tags, and SHALL NOT imply organizational policy
approval. Status SHALL distinguish supplied evidence from direct verification.
The newly authorized single metadata-only diagnostic SHALL remain PENDING
until its verified result is supplied. A verified Completed result SHALL be
recorded without inferring file/exit equality, final validation, ingestion
authority or Bronze load success.
Separately supplied verified load/validation evidence SHALL be recorded as
bounded manual Dev completion, not as hosted/platform acceptance.

#### Scenario: Only supplied first-run evidence and a new authorization exist
- **WHEN** notebook readback is reported verified and the first metadata-only job failed with System_Cancelled_Session_Statements_Failed on runtime 2.0
- **THEN** documentation records no Bronze load started and the new diagnostic as PENDING
- **AND** it claims neither successful ingestion nor automated governance proof

#### Scenario: The owner supplies verified diagnostic completion
- **WHEN** the owner verifies persisted notebook code/default Lakehouse and a passed source-app API Read gate, with a Completed TOP(0) exit reporting 10 tables/92 ordered columns
- **THEN** public metadata-preflight status becomes Completed with no source records requested or Bronze load started
- **AND** private file/exit equality and final metadata validation remain pending until independently verified

#### Scenario: The owner supplies verified manual load and target-validation completion
- **WHEN** the original conditional scope is satisfied, the real create-only load is Completed, and separately scoped target-only validation is Completed with actual result Passed and byte-exact evidence readback
- **THEN** the manual Dev pilot is recorded as completed without publishing private counts or artifacts
- **AND** hosted/native governance, Test/Prod and independent source-count fidelity remain unproven

### Requirement: Target-only validation does not imply source-count fidelity
Validation SHALL separately report job completion and the actual validation
result. It SHALL verify the 10 Delta targets, exact source-column
schema/order/types plus worker metadata columns, required-null constraints,
batch/source labels, format, snapshot and count bounds within the approved
target-only scope. Raw validator exit bytes SHALL match the actual OneLake
evidence file before reporting reconciled evidence. Actual row counts SHALL
remain private. Since the worker returns no per-table counts, validation SHALL
report `UNAVAILABLE_WORKER_DOES_NOT_RETURN_COUNTS` rather than invent source-count
equality or issue new source-count queries. Completion SHALL NOT imply live
cancellation, cross-table consistency, automatic recovery or platform proof.

#### Scenario: The job completes but its validation result fails
- **WHEN** the validation job is Completed but any required target check fails
- **THEN** completion alone is not Passed validation or manual pilot acceptance

#### Scenario: Target checks pass but worker counts are unavailable
- **WHEN** all target checks pass and no per-table worker counts were returned
- **THEN** target-only validation may report Passed with count bounds verified
- **AND** independent source-count fidelity remains explicitly unavailable, not asserted

### Requirement: Private parent receipts require real reconciled evidence
The parent evidence interface SHALL use the exact closed version-1 JSON
contract in the pilot guide. Every field SHALL be required and additional
fields SHALL fail. The parent SHALL derive counts from actual exit metadata,
verify the expected private ordered selection and retain private release/job/file
bindings. It SHALL compare the saved raw exit JSON and readback from the same
OneLake file byte-for-byte, without normalization, and record actual equal
lowercase SHA-256 digests. Verified booleans MUST reflect real checks.
Final metadata validation SHALL remain pending until exact types/nullability
and any approved integer adjustment are verified. Missing proof or mismatch
SHALL prevent a verified receipt. Receipt validity SHALL NOT grant ingestion,
authenticate the parent or imply an implemented executable bridge.
The public metadata-stage example SHALL remain synthetic/placeholders and
SHALL NOT be presented as a real post-load validation receipt.

#### Scenario: File bytes differ despite matching parsed JSON
- **WHEN** raw exit JSON and OneLake readback are semantically alike but not byte-identical
- **THEN** no verified equality receipt is emitted and reconciled evidence consumption pauses

#### Scenario: Real byte equality passes but final metadata validation is incomplete
- **WHEN** actual byte equality, digests, counts and prerequisite checks are verified
- **THEN** the parent may emit the exact receipt with metadata_validation_status pending
- **AND** ingestion_authorized remains false because this receipt never grants authority
