## ADDED Requirements

### Requirement: Isolated read-only optional enrollment verifier
The system SHALL provide a separate optional `fabric_delivery_enrollment`
package whose base import loads no WebAuthn, cryptography, CBOR or SDK module
and which is not imported or exported by core, authority, state, control or CLI
packages. It SHALL return read-only evidence only and SHALL NOT produce an
enrollment statement, root pin, grant, approval binding, store write, listener
or network operation.

#### Scenario: Verified ceremony still cannot authorize
- **WHEN** a creation and its confirmation verify
- **THEN** the result reports `execution_enabled` false and no enrollment statement
- **AND** no network, authorize, freeze, enqueue or model operation is invoked.

### Requirement: Strict bounded ceremony inputs
The system SHALL require an exact-typed operator ceremony configuration and raw
creation/confirmation JSON bytes within fixed size bounds, rejecting duplicate
keys, unknown or missing keys, floats, non-finite or integer values, BOMs,
non-canonical base64url, oversized client data, credential IDs, user handles or
signatures, and any attestation object or authenticator data outside the fixed
canonical `none`/ES256 grammar before a library decoder runs.

#### Scenario: Malformed or oversized response
- **WHEN** a response contains a duplicate key, extra field, non-canonical base64url, extension data, wrong CBOR map or oversized value
- **THEN** verification denies with a closed reason and no input echo.

#### Scenario: Chromium client data GREASE
- **WHEN** signed client data additionally contains `other_keys_can_be_added_here` with exactly the Chromium value
- **THEN** the unmodified raw bytes are verified normally
- **AND** a different value, any other extra key such as `topOrigin` or `tokenBinding`, `crossOrigin` other than `false`, or client data changed without re-signing denies.

### Requirement: Domain-separated bound challenges
The system SHALL derive the creation challenge from a domain separator, the
canonical ceremony digest and a configured creation nonce, and SHALL derive the
confirmation challenge from a different domain separator, the exact raw creation
response digest, credential ID, COSE key, ceremony digest and a distinct
confirmation nonce.

#### Scenario: Substituted creation or configuration
- **WHEN** a confirmation was produced for another creation response, credential, key, session, assignment, user handle, purpose or nonce
- **THEN** verification denies before returning evidence.

### Requirement: Actual library verification of both ceremonies
The system SHALL call the pinned `webauthn` `verify_registration_response` with
ES256 only, exact RP ID/origin and required UP/UV, and
`verify_authentication_response` with the created COSE key, exact RP ID/origin,
required UV and a counter lower bound of 0. Creation SHALL be `webauthn.create`
and confirmation `webauthn.get`. Signed flags SHALL show a single-device,
non-backed-up credential, and the user handle SHALL match.

#### Scenario: Wrong key, origin, RP, type or flags
- **WHEN** the confirmation is signed by another key or has a wrong origin, RP, client data type, user handle, missing UP/UV or backup flags
- **THEN** verification denies.

### Requirement: Honest counter and assurance reporting
The system SHALL report the verified signed confirmation counter only when it is
greater than 0 and greater than the unattested creation counter, SHALL label the
creation counter and AAGUID as unattested, and SHALL never describe either
counter as a trusted initial or current store counter. Hardware, key custody,
human identity, assignment/session authenticity, native click origin, credential
uniqueness, counter bootstrap and root custody SHALL be reported unknown.

#### Scenario: Counterless authenticator
- **WHEN** the signed confirmation counter is 0
- **THEN** verification denies as unsupported rather than inventing a counter.

#### Scenario: Unattested creation
- **WHEN** a `fmt: none` creation and valid confirmation verify
- **THEN** evidence lists hardware/custody/authenticated enrollment as unknown.

### Requirement: Fail-closed unsupported assurance profiles
The system SHALL deny any hardware-attested or other non-supported profile and
any non-`none` attestation format explicitly rather than weakening the profile.
It SHALL deny expired, not-yet-valid or over-long ceremonies given the supplied
clock and bounded uncertainty, and SHALL deny when the exact dependency pins are
unavailable.

#### Scenario: Hardware attestation requested without roots
- **WHEN** the ceremony profile requires hardware attestation
- **THEN** verification denies with `enrollment_profile_unsupported`.
