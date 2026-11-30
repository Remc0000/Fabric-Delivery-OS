# External approval state — bounded software contract

This new package is independent of the existing authority/control review.
It changes no unit1, legacy, CLI, dependency or root-document paths. It implements
local execution-confirmation challenge durability, not ingress, enrollment,
human authentication, policy authority, issuance or a grant importer.

## Exact limited interfaces, before implementation

`AuthorityStateStore.create(path: Path) -> AuthorityStateStore` exclusively creates
one new SQLite database and a fixed-size fail-closed companion guard.
`AuthorityStateStore.open(path: Path, expected_store_id: str,
expected_file_identities: tuple)` requires the exact
out-of-band store UUID, application ID, version, schema and ordinary-file
identities. Existing or failed files are never overwritten, migrated or adopted.
The store ID, observed `file_identities` pairs and caller objects are not
authority. The host must independently retain/authenticate these references;
there is no default that adopts replacement file identities on reopening.

`prepare_execution(scope: ScopeVerificationBundle, consent: bytes,
context: AuthorityContext, expires_at: int) -> PreparedChallenge`:

* Parses the exact unit1 consent grammar and independently calls unit1
  `verify_scope` under `BEGIN IMMEDIATE`; no verified Boolean/evidence input.
* Generates one CSPRNG 32-byte nonce and UUID for `FDO/consent/v1`, with unit1's
  `SHA256(domain || NUL || nonce || NUL || canonical(consent))` semantics.
* Persists the immutable canonical challenge before returning bytes for
  external presentation. A second preparation for the same binding or
  request/run/attempt/gate is denied, including terminal/expired challenges.
* Binds exact proposed current pins/context (excluding changing time,
  current counter, terminal IDs and the not-yet-issued execution challenge),
  session, policy/enrollment epoch, payload and credential/public key.
* Counter identity is RP + credential ID, with a unique canonical public key;
  userHandle/enrollment relabeling or a public-key alias cannot reset its count.
  Initial counter bootstrap is ONLY the actual verified historical scope
  signature count, equal to supplied current count, with historical pre-scope
  count equal to signed enrollment initial count. It is not a current-state
  attestation. Existing credentials cannot reset, change key or roll epoch.

`consume_execution(challenge_id: str, bundle: AuthorityVerificationBundle,
context: AuthorityContext) -> ConsumptionReceipt`:

* Acquires `BEGIN IMMEDIATE`, checks exact stored pending challenge, context,
  session, epoch, payload and credential/counter; requires the supplied
  challenge to equal stored canonical bytes and supplied counter to equal DB.
* Independently calls unit1 `verify_authority` INSIDE that transaction against
  stored challenge/current counter and the union of durable and supplied
  terminal IDs. The complete raw signature/scope/input chain is verified again.
* Uses the local wall clock, checks supplied current time both before and after
  cryptographic verification, fresh snapshot/expiry and nondecreasing persisted
  clock watermark. Crossing a clock second ambiguously fails closed rather than
  silently refreshing a caller context. Clock health/authenticity is not proven.
* Permanently appends the raw package/assertion/context hash-bound consumption
  and all unit1 replay-domain IDs, marks challenge consumed, and advances the
  exact credential/public-key/enrollment counter atomically in this ONE DB.
* Valid rejection is consumed as rejection, not execution permission.
  Semantic verification/binding/expiry failures permanently deny that challenge,
  do not advance counter and cannot be retried/reissued.

`inspect(challenge_id: str) -> StateOutcome` returns only a read-only
pending/denied/consumed outcome and digest/count references. No raw assertion,
credential, input, signed envelope or context is logged or returned in receipts.
`consume_scope(...)` always denies `state_scope_join_unsupported`.

## Deliberate narrower boundary

Unit1 `verify_scope` verifies a historical assertion but requires its count to
be no greater than supplied *current* count. It cannot consume a first fresh
scope assertion against a stored pre-scope count, nor bootstrap native/run state
before that scope exists. This unit does NOT invent a temporary higher counter
or claim a durable scope join. Historical sealed scope is cryptographically
reverified evidence, never adopted as an unused local challenge. No arbitrary
seed/counter import, epoch rollover or legacy ledger migration is supplied.

Context/pins supplied at preparation are proposed and unauthenticated. Hashing
them authenticates nothing. A privileged future host must authenticate actual
current roots, scope and context sources and protect the store before calling
these APIs. Success is local cryptographic/state evidence under those bound
proposals, never live human authority. No callbacks or generic verifier override
are exposed. Actual unit1 flaws remain review dependencies, not fixed here.

## SQLite, guard and fault semantics

Only private ordinary absolute local files are supported; Windows paths must
be on fixed D:. Reject UNC/URI/memory paths, symlink/reparse components,
nonregular/multiply linked/replaced files, wrong IDs/schema and non-DELETE
journals. Use explicit `mode=rw`, foreign keys, `synchronous=FULL`, exact schema
validation and `BEGIN IMMEDIATE`. No attachment or shared legacy ledger.
Parent directory must already exist. POSIX owner mode is not Windows ACL proof.

The companion `<database>.guard` is precreated and fsynced during initialization.
It uses binary OS descriptors (including Windows `O_BINARY`) and exact fixed
bytes, not platform text newline conversion.
Under the DB write lock, BEFORE consuming writes, arm and fsync its fixed-size
store-bound record. Only after a known successful SQL commit and identity check
may that operation clear/fsync it. A crash, rollback/storage/commit ambiguity or
uncertain guard write leaves the whole store quarantined. Open/read/write refuse
armed, malformed, missing or replaced guard. No recovery/unquarantine API.
This conservative guard is an availability stop, NOT a two-file atomicity claim.
Its durability still assumes honest local filesystem locks/fsync and protected
files. Catastrophic storage loss cannot be turned into known success.

A verified consumption's ledger/counter/replay writes are a single SQLite
transaction. Crash after commit before future handoff burns the decision:
no refund, reset or repeat. Unknown outcomes are reported as unknown and halt;
callers must not infer failure from lack of a receipt or automatically retry.
Future importer must reverify external raw signatures/current context AGAIN
and separately validate durable consumption authorization. No atomicity with
any existing coordinator/broker/grant database is claimed.

## Planned meaningful proof and stop

Focused synthetic tests will exercise fresh persisted nonce + actual ephemeral
signature consumption; binding/pin/epoch/credential/counter/expiry/replay
denials; same-challenge competing processes; rejection; rollback/commit/crash
unknown outcomes; and file/database/schema replacement denial. No full suite,
Silver harness, live sockets, model, authorize, freeze, enqueue or listener.

Use only the existing offline D: authority Python 3.13 environment and its
already installed pinned crypto libraries. No dependencies or unit1 edits.
Persist test stdout/results with exact before/after source hashes and an ordinary
artifact manifest on D:, explicitly NOT immutable attestation. This software
unit requires its own independent review; acceptance and live route remain gated.

## Tested handoff evidence

Nine focused tests passed with zero skips: exact fresh persisted/signed
approval and rejection, permanent binding/epoch/pin/credential/counter/expiry
denials, exclusive reissue/replay, competing processes, rollback and pre/post
commit failures, process exit after commit, file/schema/journal replacement,
unsupported scope join, stale clock and signed enrollment-label counter reset.
The added strict-schema regression injects `sqliteXtrig` and confirms drift
denial before consumption, counter, clock, challenge or guard mutation.
Schema enumeration escapes the literal `sqlite_` reserved prefix; `_` is not
treated as a LIKE wildcard. The original static review remains applicable to
the preceding source; narrow confirmation of this surgical delta is pending.
No live socket/freeze/authorize/enqueue/model calls were made under test guards.
No unit1/control tests or Silver/full-suite harness were run.

The existing Python executable is
`D:\Fabric-Delivery-OS\.build\authority-unit1-20261129\venv\Scripts\python.exe`
(3.13.17). Reproduction from the checkout:

```powershell
$env:TEMP='D:\Fabric-Delivery-OS\.build\authority-state-unit-20261129\temp'
$env:TMP=$env:TEMP
$env:PYTHONDONTWRITEBYTECODE='1'
& .\.build\authority-unit1-20261129\venv\Scripts\python.exe -B `
  .\.build\authority-state-unit-20261129\run-focused.py
```

The runner invokes ONLY
`-B -m unittest discover -s tests -p test_authority_state.py -v`, sets both source
and tests on PYTHONPATH, captures stdout/stderr and records before/after SHA-256
for implementation, unit1 dependencies, synthetic fixture and runner. The final
successful receipt set is under `.build/authority-state-unit-20261129/`:

* `results-1795989454791497700.json`
* `focused-1795989454791497700.log`
* `artifact-manifest-1795989454791497700.json`

Before/after source hashes match. Earlier failed/superseded draft-run receipts
are retained, not silently removed. These are ordinary editable artifacts, not
attestation or immutable logs. Cryptographic keys and source contexts are
synthetic; the clock is controlled in tests. Power-loss/directory persistence,
private Windows ACLs, authenticated source/enrollment and multi-host durability
are NOT established. Static/import/OpenSpec validation does not change that.
