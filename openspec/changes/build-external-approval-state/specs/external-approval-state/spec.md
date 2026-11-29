## ADDED Requirements

### Requirement: Immutable durable fresh execution challenge
The system SHALL exclusively persist a fresh random 32-byte nonce and exact
canonical consent/context/epoch/domain/session bindings before presentation.
Duplicate, terminal, expired or ambiguous bindings SHALL NOT be reissued.

#### Scenario: A previously prepared transaction is presented again
- **WHEN** preparation repeats the same binding or request/run/attempt/gate
- **THEN** no existing nonce is returned, overwritten or adopted
- **AND** preparation denies even if the first challenge expired or failed.

### Requirement: Cryptographic transactional counter consumption
The system SHALL independently call unit1's actual complete verification inside
BEGIN IMMEDIATE against stored challenge/current counter and durable replay
IDs, never accept caller verification evidence, and atomically append permanent
consumption and advance the exact credential/key/enrollment counter.

#### Scenario: Two local processes claim the same affirmation
- **WHEN** both compete with an actual signed package for the same challenge
- **THEN** at most one consumption and counter advance commit
- **AND** neither outcome is an execution grant.

#### Scenario: A signed rejection is verified
- **WHEN** the exact rejection package verifies
- **THEN** the rejection is permanently consumed with its assertion counter
- **AND** no execution permission is produced.

### Requirement: Permanent denial and conservative storage ambiguity
The system SHALL burn semantic verification/expiry/binding failures without
advancing counter and quarantine uncertain storage/rollback/commit outcomes.
DELETE journal, FULL synchronization, exact schema and ordinary-file identities
SHALL be checked. No automatic recovery, migration or refund SHALL be exposed.

#### Scenario: Process or storage fails before a known receipt
- **WHEN** rollback/commit or post-consumption handoff outcome is uncertain
- **THEN** guard or committed terminal state prevents automatic reuse
- **AND** the caller receives an unknown outcome, not success or refund.

#### Scenario: Unexpected object resembles an internal SQLite name
- **WHEN** a nonreserved trigger named `sqliteXtrig` is added to a disposable store
- **THEN** exact schema enumeration includes it and denies schema drift
- **AND** no consumption, counter, challenge, clock or guard mutation occurs.

### Requirement: Honest source and unsupported scope boundary
Caller context, pins and store IDs SHALL remain proposals, not authenticated
human/policy authority. Fresh scope consumption SHALL be explicitly unsupported
until unit1 supports verification against pre-scope current stored count.

#### Scenario: Caller proposes a higher counter or a verified Boolean
- **WHEN** caller data attempts to replace cryptographic verification or stored counter
- **THEN** consumption denies
- **AND** no scope-counter trust fallback is performed.

### Requirement: Independent bounded software proof
The system SHALL add only isolated new state files, use offline existing
libraries and synthetic ephemeral keys, and persist exact source-bound ordinary
test receipts without claiming immutable attestation, hosting ACL or sandbox.

#### Scenario: New state tests run
- **WHEN** focused crypto/race/fault/file cases execute
- **THEN** no live socket, model, authorize, enqueue, listener or legacy integration is called
- **AND** unit1/control/root documents and dependencies remain unchanged.
