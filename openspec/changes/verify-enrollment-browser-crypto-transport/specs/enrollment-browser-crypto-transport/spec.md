## ADDED Requirements

### Requirement: Verify actual serializer output cryptographically
The regression SHALL pass actual installed-Node creation and confirmation
serializer stdout bytes to the configured Python verifier using synthetic
fmt:none creation and real ES256 signatures, preserving opaque buffers and the
closed transport shape.

#### Scenario: Known Chromium member crosses the language boundary
- **WHEN** both responses contain the exact known Chromium `other_keys_can_be_added_here` value
- **THEN** verification accepts the actual Node output with signed counters 0->1 and 5->6
- **AND** creation remains unattested and execution remains disabled

### Requirement: Preserve exact creation binding and signed bytes
The harness SHALL serialize creation once and bind confirmation to those exact
returned bytes. It SHALL retain signature and binding denials after mutation.

#### Scenario: Creation is re-spaced after confirmation is signed
- **WHEN** semantically equivalent raw creation bytes are substituted
- **THEN** verification denies the raw-creation binding mismatch

#### Scenario: Confirmation challenge is not raw-creation-bound
- **WHEN** a real signed confirmation carries the creation-domain challenge
- **THEN** verification denies the binding mismatch

#### Scenario: Signed response bytes change without resigning
- **WHEN** client JSON is re-spaced, known Chromium metadata is stripped, or authenticator counter bytes are modified without resigning
- **THEN** verification denies the cryptographic confirmation

#### Scenario: Signed counters violate the existing profile
- **WHEN** the signed confirmation counter is zero, equal to creation, or decreasing
- **THEN** verification denies without manufacturing trusted initial state

### Requirement: Retain bounded reproducible offline evidence
The regression SHALL require explicitly configured compatible installed Node
and crypto dependencies without skips or downloads, retain exact source/harness
hashes and commands before execution, scrub child credentials, and guard external
effects. New state SHALL remain privately on D:.

#### Scenario: Local proof completes
- **WHEN** focused tests and matching strict OpenSpec validation pass
- **THEN** ordinary logs and structured counts are retained
- **AND** human review, real-browser/hardware acceptance and live authority remain separate
