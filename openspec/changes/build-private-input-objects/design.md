## Decisions

Require an explicit existing ordinary private directory on fixed local Windows
D:. Reuse the existing host path and exclusive fsynced writer rather than
duplicating supported path/junction/ADS/device rules. Reuse reviewed guarded
state transactions with a separate input-only SQL/application/guard identity;
open requires exact independently retained store/file identities and a
last-successful metadata/time snapshot. Only a successful freeze advances the
cached snapshot; never recompute/publish one for an unknown committed outcome.
Private
protected ancestors/ACLs remain required, not proved by modes or shared-host tests.

Validate canonical UUID4 request IDs, SHA256 digests, exact non-BOM UTF-8 bytes
1..65536 and finite integer times using the existing authority scalar grammar.
Generate the storage UUID internally. Persist exact BLOB bytes and a canonical
reference in one SQLite transaction; request/storage IDs are unique forever.
Never adopt, overwrite/delete/retry even the same bytes or a quarantined store.
No inherited authority operations are exposed by the public composition wrapper.

Read under the existing strict schema/identity/guard transaction, bound BLOB/
record reads before materializing, and reject noncanonical/duplicate/extra fields,
tampered bytes/metadata, clock rollback and expiry. Explicit read requires the
original outside-protected expected reference; inspect returns inert metadata,
not authority. A constructed or file-derived receipt is not authentication.

Commit/guard uncertainty invokes existing dirty-guard/in-memory quarantine;
readable bytes never clear a dirty guard. Final guard-clear failure can still
look healthy on disk; the protected prior snapshot must deny adopting unknown
committed rows. Require external successful outcome receipts and operator
reconciliation, never derived replacement pins or claimed atomic recovery. Database and
guard are not atomic with each other or scope/registry/grant/spend/outbox state.
Windows directory fsync/power-loss/ACLs remain host obligations.
No purge, recovery, projection, signer, upload listener or model interface.
