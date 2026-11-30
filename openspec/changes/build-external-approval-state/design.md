# Exact bounded design

The interface/state/fault contract is `docs/external-approval-state.md`, written
before implementation. Base imports are stdlib only; explicit preparation and
consumption lazily invoke the existing optional authority verifier.

One new database contains meta/clock, exact credential counters, immutable
challenges, permanent consumptions and unit1-domain terminal identifiers.
Its application ID is `0x46444153`, version 1; schema SQL is exact, no migration.
The independently expected store UUID binds a fixed-size ordinary companion
guard. DELETE journal + FULL sync + BEGIN IMMEDIATE serialize local processes.
No four/five-file or guard/database atomicity is claimed.

Each prepare binds canonical consent and known proposed context/pins, session,
credential/key/enrollment/policy epoch and exclusive request/run/attempt/gate.
Actual scope signatures establish only the narrow bootstrap count; caller
context authenticity remains external. Only consent-domain challenges are
implemented. Fresh scope consumption remains unsupported because unit1 needs
already-post-scope current count/native state; no trust-shaped fallback.

Consume verifies original unit1 chain with stored challenge/counter and durable
terminal identifiers while holding the SQLite write transaction. Successful
consumption/rejection advances counter and appends permanent hash references.
Semantic denial permanently burns that challenge without advancing counter.
Before write attempts the guard is armed/fsynced; uncertain storage outcomes
quarantine rather than refund/retry. No automatic recovery or reenrollment.

Tests use offline existing libraries and ephemeral synthetic keys, two D:
processes for a race, and injected DB/commit faults. Results bind exact source
hashes but are ordinary editable receipts, not authentication/attestation.
