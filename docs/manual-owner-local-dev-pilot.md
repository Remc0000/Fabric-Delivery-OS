# Manual owner-local Dev SQL-to-Bronze pilot

**Completed manual Dev pilot in supplied verified evidence, not hosted runtime
or platform acceptance.**
The [pilot OpenSpec](../openspec/changes/specify-manual-owner-local-dev-pilot/specs/manual-owner-local-sql-bronze-pilot/spec.md)
defines this separately authorized private execution path.

## Three different boundaries

| Path | What it establishes | What it does not establish |
| --- | --- | --- |
| Offline compiler and builders | Version-2 Dev-only compiler is implemented and human-merged through [PR #22](https://github.com/Remc0000/Fabric-Delivery-OS/pull/22); supplied private offline builder checks passed. Version 1 retains three stages. | Source authentication, metadata compatibility, a successful load or live governance. |
| Manual owner-local pilot | Privately bound owner-run metadata preflight, create-only load and target-only validation completed under the original conditional scope authorization. | A native GitHub grant, hosted Delivery-OS agents, automated approval, Test/Prod, promotion/deployment or independent source-count fidelity. |
| Intended hosted governance | Offline registry/grant/spend/outbox components and broader proposals describe pieces of a future path. | No installed hosted path, evidence-to-grant service, Test/Prod or automated promotion/deployment has been demonstrated. |

The human separately accepted bootstrap documentation through PR #21 and this
manual-pilot documentation through PR #23 on 2026-11-29. These merges grant no
hosted runtime or later-stage execution authority. Private provisioning is
supplied context, not a new operation performed by this documentation work.

## Exact pilot bounds

- User-selected synthetic demo data: **10 SalesLT tables, all 92 columns**.
  Exact object/column mappings remain in the private contract.
- **10,000,000 rows per table**, **120 seconds per query**, **30 minutes per job
  including queue time**. Over-cap reads fail rather than truncate. The owner
  must verify deadline/cancellation enforcement; offline compilation does not
  supply a hosted queue watchdog or cap a cloud invoice.
- **Create-only** Bronze snapshots: no overwrite, automatic job retry or
  rollback. A later failure may leave earlier table commits; ambiguous effects
  require private reconciliation and separately authorized recovery.
- Dev-only version 2 cannot supply Test/Prod or promotion. Version-1 behavior
  and the compiler's general limits are unchanged.

## Owner/operator sequence and pause conditions

1. **Bind scope privately.** Verify the approved Dev release, exact existing
   workspace/Lakehouse, selected objects/columns and current authorization.
   Deployment of notebook definitions is not authorization to ingest.
2. **Establish both reader gates.** The dedicated app needs exact Fabric
   SQLDatabase item **Read**, plus a contained external SQL user with SID based
   on its client GUID and **SELECT on exactly the selected objects**.
   Workspace-wide Viewer/ReadData is not a substitute. Correct SID/SELECT or a
   global app API tenant setting alone does not prove item access.
3. **Use the unavoidable portal step.** Exact sharing write support was not
   found in the supported public API. An authorized operator grants Share/Read
   in the portal, then verifies effective access. Do not invent an internal
   sharing API or broaden source rights to bypass a failure.
4. **Separate owner execution from SQL authentication.** The owner manually
   runs the notebook and obtains the dedicated reader credential via Key Vault.
   The secret exists in a protected vault with validity **no longer than
   24 hours**. No owner/default-auth SQL fallback is allowed. Keep all actual
   references, values and credential evidence private; this arrangement is
   not a claim of organizational policy approval.
5. **Pass metadata before ingestion.** Run exact-column `TOP(0)` live metadata
   preflight for every selected object. Preserve SQL nullability and validate
   types strictly. Only **RevisionNumber, Status and OrderQty** may use actual
   runtime metadata for the approved **int/smallint-only** adjustment, never
   casts. Any changed candidate must be privately reviewed/bound/read back;
   original first-run artifacts remain immutable.
6. **Handle diagnostics safely.** The new private diagnostic candidate uses
   phase-specific safe errors, no broad catch-all and no secret/record logging.
   Authentication, metadata or runtime failure blocks ingestion. A single
   metadata diagnostic authorization does not authorize another run or a load.
7. **Poll without redirecting credentials.** API 202 responses may provide
   regional Location hosts. For token-bearing operations use documented public
   operation/job endpoints derived from authenticated operation/job IDs,
   never forward tokens to arbitrary Location origins. Pause if supported
   routing or IDs cannot be verified.
8. **Load only under separate exact authority.** After all metadata passes and
   source/load authorization is verified, enforce the finite limits and
   create-only behavior. On timeout/cancellation/failure, stop and reconcile
   privately; do not automatically retry, overwrite or roll back.

## Supplied evidence and current status — 2026-11-29

This public record uses sanitized evidence supplied by the coordinating owner;
this documentation update did not inspect private artifacts or run live checks.

| Evidence | Status and limitation |
| --- | --- |
| Private offline build and final bridge | Completed. Final bridge accepted live schema without type or SQL-nullability changes; exact compiled worker payload bytes unchanged. Offline success alone is not live execution proof. |
| First real private notebook | Created; persisted code and Lakehouse readback verified in supplied evidence. |
| First metadata-only job, Fabric runtime 2.0 | **FAILED** with `System_Cancelled_Session_Statements_Failed`. No Bronze load started in that first attempt. The job result alone does not establish root cause. |
| Reader before sharing correction | Supported admin access audit initially found no exact item access; app SQL login rejected with SQLSTATE `28000`. SID and 10 selected-object SELECT grants were verified correct; the relevant global app API tenant setting was already enabled. |
| Portal correction | User Share/Read was followed by a passed source-app item API Read gate in supplied verified evidence. |
| One newly authorized TOP(0) diagnostic | **Completed**. Exact persisted notebook code/default Lakehouse verified before execution; 10 tables/92 ordered columns. This diagnostic requested no source records and started no load. |
| Metadata exit/file reconciliation | **Completed**. Authoritative API exit UTF-8 bytes equal the actual OneLake metadata file; raw proof privately persisted. The initial local-copy mismatch was Windows text-mode LF-to-CRLF conversion. |
| Original conditional load/validation scope | Already explicitly approved and sufficient for the unchanged bounded owner-local scope. The additional approval covered only the diagnostic rerun, not a replacement load approval or native grant. |
| Runtime guard checks | 15 private targeted dispatcher tests, including cancellation. The metadata run completed within the bound; no live cancellation is claimed. |
| Real create-only Dev load | Job **Completed**. No retry, rollback, overwrite or new tenant changes. |
| Separately scoped target-only validation | Job **Completed**, actual result **Passed**. Raw validator exit bytes equal the actual OneLake evidence file. All 10 Delta targets exist; exact source-column schema/order/types plus worker metadata columns, required-null checks, batch/source-label checks, format/snapshot/count bounds passed. |
| Target counts versus source fidelity | Aggregate target row counts verified privately; actual counts are not published. Independent source-count equality is **not proven**: validation reports `UNAVAILABLE_WORKER_DOES_NOT_RETURN_COUNTS`. |

The completed diagnostic reported Spark 4.1.1 and only these observed types:
binary, boolean, decimal(19,4), decimal(8,2), int, smallint, string and timestamp.
Final bridge acceptance required no type or SQL-nullability adjustment and
left the exact compiled worker payload bytes unchanged.

Target validation found zero required-null violations, zero wrong-batch rows
and zero wrong-source-label rows. It validated target format, snapshot and count
bounds, not independent equality with source counts: the worker does not return
per-table counts. This target-only validation did not introduce source-count
queries or a cross-table point-in-time consistency guarantee.

The bounded manual Dev pilot is complete. Remaining platform/hosted runtime,
native automated approvals, Test/Prod, promotion/deployment and independent
source-count fidelity are **not proven**. No public row counts, private hashes
or installation details are evidence attachments to this summary.

## Exact private parent receipt interface — version 1

This is a documentation-only metadata-stage evidence interface, not an executable bridge,
authenticated evidence service or approval adapter. The parent emits an actual
receipt only after verifying the saved raw exit JSON against bytes read back
from the same private OneLake file. No guessed/synthetic approval is accepted.

The following public example remains synthetic/placeholders for the
metadata-only stage; its pending/false values are not the current post-load
pilot status, and this interface does not describe a load-validation receipt.
All fields below are required, with no additional fields. Strings and booleans
must have their exact JSON types; integer counts/version must be integers,
not booleans. All literals shown are fixed except the two digests and
`metadata_validation_status`, which permits only `"pending"` or `"passed"`.

```json
{
  "receipt_schema_version": 1,
  "evidence_kind": "manual_dev_sql_bronze_metadata_preflight",
  "job_status": "Completed",
  "persisted_notebook_code_verified": true,
  "default_lakehouse_verified": true,
  "source_item_read_verified": true,
  "table_count": 10,
  "ordered_column_count": 92,
  "raw_exit_sha256": "<64 lowercase hex characters>",
  "onelake_exit_sha256": "<64 lowercase hex characters>",
  "exit_bytes_equal": true,
  "metadata_validation_status": "pending",
  "source_records_requested": false,
  "bronze_load_started": false,
  "ingestion_authorized": false
}
```

The displayed digest placeholders are not valid receipt values. Compute SHA-256
over the actual raw byte sequences, without reserialization, whitespace or
newline normalization. Require byte-for-byte equality as well as equal
64-character lowercase hexadecimal digests. Derive counts from actual exit
metadata and confirm the private expected ordered selection. Verification
booleans require real parent checks, not values copied from this example.
Use `"pending"` until final exact type/nullability validation and any approved
int/smallint-only adjustment are verified; only then use `"passed"`.

The parent retains exact release/job/file bindings and verification evidence
privately. Missing proof, failed job, mismatch, invalid fields/counts or a wrong
file produces no verified receipt and blocks consumption as reconciled evidence.
Even a valid `"passed"` receipt grants no ingestion authority: the false
`ingestion_authorized` field describes this receipt's lack of authority, not
whether an independent private human authorization exists. Authenticating the
parent and joining evidence to real authorization are not implemented here.

## Public/private boundary

Private contracts, releases, notebook artifacts and receipts stay outside this
public repository and its Actions logs. Do not publish secrets, real IDs/names/
endpoints, secret-version URLs, identity numbers or private exception tags.
Do not export records or feed raw runtime logs to agents. Public summaries are
not private receipts, security-policy approval or permission to execute.
