## ADDED Requirements

### Requirement: Isolated read-only optional verifier
The system SHALL provide a separate optional `fabric_delivery_authority` package
without imports/exports from existing core/CLI/model paths or changes to legacy
schemas, evidence conversion, coordinator or grant stores. Reuse of SDK-free
canonical/identifier/request helpers SHALL be permitted. It SHALL return
execution-disabled evidence only.

#### Scenario: Verified fixture cannot authorize execution
- **WHEN** all cryptographic and transaction checks pass
- **THEN** the result is read-only verification evidence requiring later independent re-verification
- **AND** no approval binding, grant, ledger write, listener or execution is produced.

### Requirement: Strict bounded authenticated record chain
The system SHALL reject unknown/missing/duplicate keys, wrong primitive types,
unsupported schemas, malformed/oversized JSON/CBOR and unbound signed metadata.
Root-pinned policy/enrollment signatures and exact scope/input/consent/authority
record bindings SHALL be required.

#### Scenario: Signed but unbound input
- **WHEN** an otherwise valid signature covers a different actor, request, input, epoch, policy, budget, run or gate
- **THEN** verification denies without treating the signature as generic authority.

### Requirement: Actual cryptographic verification
The system SHALL use reviewed exactly pinned WebAuthn/PyJWT/cryptography libraries
and fixed ES256 keys, issuer/audience/purpose pins, original signed bytes and
domain-separated exact fresh challenges. RP/origin/type/UP/UV/counter/credential
ownership and accepted assurance versions SHALL be checked.

#### Scenario: Missing presence or wrong verifier context
- **WHEN** an assertion has wrong origin/RP/challenge/user, lacks signed UP/UV, reuses a counter or lacks current enrollment assurance
- **THEN** verification denies even if account metadata or another signature appears valid.

### Requirement: Honest current-state and assurance limitations
The system SHALL require exact current policy/enrollment/native/budget/challenge/
counter/revocation context while making no claim that caller JSON authenticates
that context, that an enrollment statement proves custody, or that metadata
proves historical bypass enforcement. No durable replay service SHALL be claimed.

#### Scenario: Reused or unauthenticated state
- **WHEN** current context is absent, mismatched, revoked, expired or indicates a burned challenge/decision
- **THEN** verification denies
- **AND** later integrations must authenticate, refresh and atomically burn their own durable state.

#### Scenario: Matching caller-created roots do not prove context provenance
- **WHEN** synthetic signatures and a caller-constructed matching context verify
- **THEN** the evidence remains execution-disabled and does not attest authentic root enrollment or current-state acquisition
- **AND** a later privileged importer must obtain its own authenticated context and independently verify original inputs again.

### Requirement: Explicit expiry and role isolation
The system SHALL bind signed envelope timestamps exactly to their records,
check actual join/OIDC and absolute authority ceilings plus current execution
challenge expiry, and contain the full current clock-uncertainty interval.
Root, issuer, observer, reviewer and transport public keys SHALL not cross roles.
Valid rejection evidence SHALL remain explicitly distinguishable from approval.

#### Scenario: Signature is valid but expiry or privilege binding is unsafe
- **WHEN** an envelope relabels record time, a current ceiling expires, a key crosses roles or the current clock interval crosses an expiry edge
- **THEN** verification denies without producing execution authority.

#### Scenario: Reviewer signs a rejection
- **WHEN** a fully bound rejection assertion and package verify
- **THEN** the result explicitly records rejection
- **AND** execution remains disabled and conversion to an approval binding remains unsupported.

### Requirement: Bounded synthetic proof
Tests SHALL exercise actual signed fixtures, cryptographic and parser denials,
record binding and dependency/import isolation without real credentials, private
source data, ledgers, network or model operations. Passing tests SHALL NOT imply
an enrollment ceremony, live approval service or complete authority.

#### Scenario: Optional verifier is imported or tested
- **WHEN** base imports or synthetic verification run
- **THEN** current model/CLI/core paths remain unchanged
- **AND** no network, authorize, enqueue or grant conversion is called.
