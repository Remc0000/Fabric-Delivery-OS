## Context

The implemented, human-merged version-2 compiler exports a private Dev-only
release offline. Version 1 retains three frozen stages and unchanged behavior.
The manual owner-local pilot is a different execution path, not installation
or live activation of Delivery-OS governance.

## Decisions

### Freeze the private pilot scope

The user selected all 92 columns of 10 SalesLT tables as synthetic demo data.
Private mappings bind the exact objects, columns and existing Dev target.
The pilot applies a 10,000,000-row ceiling per table, 120-second query timeout
and 30-minute job deadline including queue time. These are operator-enforced
pilot constraints, not a claim that the offline compiler implements a hosted
queue watchdog. Create-only writes cannot overwrite existing tables.

### Separate owner execution from source-reader authentication

The owner runs the notebook manually and retrieves a dedicated SQL-reader
credential through Key Vault. The protected secret has validity no longer than
24 hours; concrete references and values remain private. The source reader
needs both exact Fabric SQLDatabase item Read and a contained external SQL user
whose SID is based on the client GUID, with SELECT on exactly the chosen objects.
Workspace-wide Viewer or ReadData is not a substitute. Owner/default-auth SQL
fallback is forbidden.

Exact sharing write support was not found in the supported public API.
An authorized operator uses the portal Share/Read step and verifies effective
access; no guessed/internal endpoint is part of this contract. A tenant API
setting, correct SID or SQL grants alone does not prove item access.

### Metadata gate and immutable candidates

All exact-column TOP(0) live metadata checks must succeed before ingestion.
Preserve SQL nullability and validate types strictly. Only RevisionNumber,
Status and OrderQty may receive the separately approved int/smallint adjustment
using actual runtime metadata, never casts. A changed private candidate requires
fresh binding/readback and review; the original first-run artifacts stay immutable.
Phase-specific safe errors distinguish authentication, metadata and runtime
failures without a broad catch-all or secret/record logging.

### Trusted polling and bounded recovery

An API 202 Location can point at a regional host. Token-bearing polling must
use documented public operation/job endpoints reconstructed from authenticated
operation/job IDs, not forward tokens to arbitrary Location origins. Unexpected
origins or unverifiable IDs cause a pause, not invented API use.

Timeout, cancellation or a failed metadata check blocks ingestion. There is
no automatic job retry or rollback. A later load failure can leave partial
create-only commits; an owner reconciles private state before separately
authorizing recovery. One newly authorized diagnostic run is not a load retry
or permission for another job.

## Trust boundaries and verification limits

Public documentation contains sanitized scope/status only. Private contracts,
releases, notebook artifacts, receipts, identity mappings, logs and source data
stay outside this repository and public Actions logs. Do not publish real IDs,
names, endpoints, secret-version URLs, identity numbers or exception tags.
The short-lived private credential arrangement implies no organizational
policy approval.

Supplied evidence records successful private offline builder checks, persisted
notebook code/Lakehouse readback, and one failed metadata-only job on runtime 2.0.
No Bronze load started. After user Share/Read, the coordinating owner supplied verified completion of
the one authorized TOP(0) diagnostic: persisted code/default Lakehouse checked
before execution, source-app API Read gate passed, 10 tables/92 ordered columns
in exit metadata, and no requested records or Bronze load.
Private file/exit byte equality and final type/nullability validation remain
pending. None of this proves native GitHub grants, automated governance, hosted
agents, Test/Prod or promotion/deployment automation.

### Exact evidence interface, no fabricated bridge

The pilot guide specifies a closed version-1 private parent receipt with actual
raw/OneLake SHA-256 digests, byte equality, verified notebook/Lakehouse/item Read
checks, observed counts and pending/passed final metadata validation. The parent
must verify real bytes and retain private release/job/file bindings. A mismatch
or missing proof prevents a verified receipt. Receipt validity is not approval;
it always states that this evidence interface authorizes no ingestion.
No executable receipt consumer, authorization join or bridge is implemented.
