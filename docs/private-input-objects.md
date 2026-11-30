# Private immutable input objects

The optional `fabric_delivery_input_objects` package freezes supplied private
UTF-8 bytes in a separate guarded input-only local database. It does not fetch
an issue, authenticate an upload, issue an input seal, run a model or grant
execution. Human review and live acceptance are still pending.

## Supported private boundary

Use one protected ordinary directory on the Windows fixed D: drive and a
trusted operator/service caller. Network shares, reparse points, path aliases,
ephemeral containers and distributed storage are unsupported. Existing host
path validation and the reviewed authority-state transaction/guard machinery
are reused, not replaced. The public wrapper exposes no inherited authority
or counter operations.

`PrivateInputObjectStore.create(directory)` exclusively creates
`input-objects.sqlite` and its companion `.guard`. The separate application ID,
schema-1 SQL and `FDOINPUT1:` guard never open/migrate another state schema.
Retain the returned `store_id`, both `file_identities` and `snapshot_digest`
independently in private installation configuration. Reopen with all four:
When loading JSON configuration, normalize the two nested file-identity pairs
back to tuples; the API intentionally accepts exact tuples, not arbitrary lists.

```python
from fabric_delivery_input_objects import PrivateInputObjectStore

# directory and retained identities come from protected private configuration.
store = PrivateInputObjectStore(directory, store_id, file_identities, snapshot_digest)
reference = store.freeze(
    request_id, supplied_bytes,
    expected_digest=approved_input_digest, expires_at=exact_deadline,
)
private_bytes = store.read(reference)
# Retain store.snapshot_digest with the successful reference before any reopen.
```

There is no new installer, CLI command, upload endpoint, signer, purge, recovery
or automatic retry. Do not expose these methods as model tools or put private
configuration, BLOBs, references or store/file identities in public repositories.
The snippet is an API shape, not permission to ingest actual records.

## Immutable bytes and expected references

Inputs must be exact `bytes`, 1..65536 bytes, strict UTF-8 without BOM. No text
normalization occurs: CRLF, NUL and non-ASCII bytes remain exact. Request and
generated storage IDs use the existing canonical UUID4 grammar. SHA-256 must
match independently supplied expected bytes; this match is not authenticated
human scope. Deadlines are integer exclusive bounds after creation, at most
3600 seconds. Clock rollback, invalid provider values and late return are denied.

One unique request/storage row contains a bounded canonical reference and exact
BLOB, committed together under `BEGIN IMMEDIATE`, FULL synchronous and the
existing DELETE-journal/guard protocol. There are at most 512 objects. Request
IDs stay spent after expiry; changing bytes or reopening never creates another
object for that ID. Failed validation before a write need not spend a request.
A committed write whose final clock check fails remains spent, not undone.

Every operation binds the last successful metadata-catalog/time snapshot.
Only a successfully returned freeze advances the cached `snapshot_digest`;
there is no method to derive/adopt a new pin after an unknown outcome. Unknown
committed rows or stale catalog pins deny reopen/read, even if final guard
clearing left a healthy-looking disk guard. Different writers must synchronize
protected successful receipts/pins, not derive them from untrusted disk state.
The snapshot binds metadata, not a substitute for each read's raw-byte digest.

Read requires the exact protected original `FrozenInputReference`; dictionary,
forged field types, changed IDs/digest/length/window and noncanonical/duplicate/
extra metadata are refused. Reads bound SQL BLOB materialization, revalidate
UTF-8/digest/length and both metadata IDs under the exact schema/identity/guard
transaction, and check time again before return. `inspect(request_id)` returns
only inert private metadata. It does not authenticate a previously uncertain
write or authorize adopting it.

The reference fields align with the existing unsigned `input_seal` grammar
(`storage_object_id`, request, digest and byte count). A parser match neither
creates a signed seal nor substitutes for authentic fresh scope, run linkage,
WebAuthn consent or an externally issued execution grant. The JSON receipt
contains reference metadata/digest and fixed unknowns, never input bytes;
`execution_enabled` is always false.

## Faults and resumption

The existing armed guard and in-memory halt refuse observed uncertain commit/
write outcomes; a retained dirty guard denies new opens. Complete readable
SQLite rows do not clear a dirty guard. Do not edit/delete guard/database files
or recreate/adopt a store to make a failed attempt succeed.

**Database and guard are not one atomic power-loss transaction.** In particular,
an error while clearing the guard may leave a healthy-looking guard on disk
while the original instance is halted. The separately retained last-successful
snapshot denies adopting newly committed unknown rows in that case; missing
or derived replacement pins must never be treated as success. File identities,
modes, SQLite durability
and an inert inspection are not proof of original receipt delivery, reliable
storage, private ACLs or safe recovery. Preserve external outcome receipts;
after any uncertainty or interruption, park the affected store and require
operator reconciliation rather than automatically reopening/adopting rows.
This package adds no recovery protocol and proves no shared-host isolation.

The input store is also not atomic with scope, registry, authorization, spend,
outbox or ceremony databases. Authenticated ingress, original approved input
binding, signed seals, roots, host ACLs/clock/durability and live integration
remain independent prerequisites. Installing the optional package does not
clear them or activate a worker.

## Software evidence

Fifteen focused synthetic source cases passed with zero failures/errors/skips
and all five parent socket/grant/freeze/enqueue/model guards at zero.
Independent static review and a narrow snapshot-pin follow-up found no
vulnerabilities. Source hashes, harness/log and receipts are retained privately
on D:. They exercise
disposable synthetic byte/state writes only. The first combined source harness
incorrectly re-executed under Windows spawn; its failed receipts were preserved,
not counted as an unchanged-authority-state proof.
Parent network/grant/freeze/enqueue/model guards are separate from intentional
input-store persistence and from full-suite synthetic authority/runtime APIs.
No actual source input, live seal, cloud change or model dispatch is proved.

Exact frozen code `65c1570bb27dba77d11d9ee7d03c582de2b93104` was built as
whole-wheel SHA-256
`ba64e8463a9a1ed25a22d31cc91b220398acc281e6a34f950dac096e6bfe4a2d`.
A distinct fresh ordinary CPython 3.14.10 installation reused all 38 verified
compatible cached vendor wheels, with no new package acquisition. The frozen
public verification runner passed **602 cases across 42 test modules**, zero
failures/errors/skips; all **50 Python files/11 packages/55 RECORD entries**
matched and stayed unchanged with matching installed paths. The additional
hashed synthetic worker fixture is not a test module.

The full report SHA-256 is
`b2d5c66295baac549847719ba2d170c6aa94d2dce401c060eca00960df872df9`.
Its parent guard observed nine permitted loopback connects, zero DNS/outbound;
full-suite synthetic grant/model APIs and frozen source/script/Node children
were intentionally exercised, not an aggregate zero-call sandbox.
A separate actual installed isolated import observed zero sockets and loaded
no HTTP, crypto or model SDK packages. Core-only snapshot digests still omit
optional packages; the entire wheel/all-package map binds this new package.
Documentation changes after the code freeze do not replace that tested source.
Human implementation acceptance, protected snapshot receipt handling and every
authentic host/scope/seal/live gate remain pending.
