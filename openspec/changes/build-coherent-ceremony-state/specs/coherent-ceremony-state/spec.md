## ADDED Requirements

### Requirement: Durable candidate ceremony before presentation
The system SHALL persist independent fresh creation and confirmation nonces
before presentation, bind one exact creation response, and independently verify
both raw responses during locked enrollment consumption. It SHALL retain only
an inactive verified-key/count candidate until separately root-pinned fresh
scope verification succeeds.

#### Scenario: Actual confirmation is not active authority
- **WHEN** the stored creation-bound confirmation has a valid signature
- **THEN** the ceremony is burned and a candidate is stored without an active
  credential counter, signer, enrollment statement or execution grant

### Requirement: No invented pre-dispatch completion
The system SHALL persist an inert scope nonce and exact payload/proposed signed
record bytes before an assertion, seal or run exists. It SHALL not accept roots
at preparation or fabricate completed context to use the full verifier.

#### Scenario: Complete registered run joins the fresh assertion
- **WHEN** the exact scope challenge and actual locked pre-count are consumed
  after the assertion, seal and registered run exist
- **THEN** full fresh-scope cryptographic verification SHALL run inside the write
  transaction and atomically advance the same credential counter

### Requirement: Exact spent predecessor with permanent replay
The system SHALL preserve unique scope/evidence/seal/package identifiers and
fresh-only challenge/digest/upload burns. Consent SHALL require its exact
committed predecessor inside the same transaction and reverify all signatures
without clearing caller or durable replay identifiers.

#### Scenario: Historical consent follows fresh consumption
- **WHEN** a committed scope is later reverified for its exact consent
- **THEN** its original pre-count and current shared counter SHALL be used and
  consent SHALL advance that same counter without treating scope as unspent

### Requirement: Legacy and uncertainty boundaries
The system SHALL preserve schema-1 APIs/storage identity, deny migration,
replacement, key alias/reset and epoch rotation, permanently deny known semantic
failures without advancing counters, and quarantine uncertain storage outcomes.
No receipt or context SHALL authenticate ingress, custody, clock or grant.

#### Scenario: Uncertain commit cannot be retried
- **WHEN** a storage or commit outcome is unknown
- **THEN** the store SHALL remain quarantined without recovery, adoption, refund,
  nonce reissue or a success-shaped result
