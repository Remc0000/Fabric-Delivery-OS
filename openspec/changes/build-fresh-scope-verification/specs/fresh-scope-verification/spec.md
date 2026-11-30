## ADDED Requirements

### Requirement: Fresh scope assertion against a locked pre-assertion counter
The system SHALL provide a read-only `verify_fresh_scope` that requires the
context prior and current scope counters to equal the same caller-locked
value `k`, verifies the actual WebAuthn assertion against `k` with the
existing pinned library and profile, and returns the verified counter only
when it is strictly greater than `k`. It SHALL NOT derive or accept a
post-assertion counter from the assertion, enrollment or caller.

#### Scenario: A newly signed scope assertion advances the locked counter
- **WHEN** the complete signed package carries an assertion counter `n > k`
- **AND** every shared and fresh binding matches the exact current context
- **THEN** execution-disabled `fresh_scope` evidence with `new_sign_count = n`
  is returned
- **AND** no database, counter, grant or replay state is written.

#### Scenario: Counter is not fresh or the pre-counter is inconsistent
- **WHEN** `n <= k`, or prior and current context counters differ
- **THEN** verification is denied with a sanitized closed reason.

### Requirement: Exact Chromium clientDataJSON GREASE member
The system SHALL accept, on fresh scope, historical scope and consent
assertions, the optional signed clientDataJSON member
`other_keys_can_be_added_here` only with the exact string value `do not
compare clientDataJSON against a template. See https://goo.gl/yabPex`, and
SHALL continue to deny every other unknown member or value.

#### Scenario: Chromium-shaped signed client data
- **WHEN** a genuinely signed assertion's raw clientDataJSON contains the
  exact GREASE member with otherwise valid type, challenge, origin and
  `crossOrigin: false`
- **THEN** verification proceeds exactly as without the member.

#### Scenario: Other members, values or unsigned bytes
- **WHEN** the member value differs or is not a string, the member is
  duplicated, another unknown member, `topOrigin`, `tokenBinding` or
  `crossOrigin: true` is present, or the signed bytes are changed without a
  new signature
- **THEN** verification is denied with a sanitized closed reason.

### Requirement: Historical scope semantics unchanged
The system SHALL keep `verify_scope` and `verify_authority` behavior, APIs and
denials unchanged; fresh mode SHALL be selectable only by the new entrypoint
through an internal keyword-only Boolean.

#### Scenario: Historical and fresh packages are cross-checked
- **WHEN** a historical package with `n <= current` is verified
- **THEN** `verify_scope` accepts it and `verify_fresh_scope` denies it
- **AND** a fresh package with `n > current` is denied by `verify_scope`.

### Requirement: Fresh-only exact bindings
The system SHALL require, in addition to all historical policy, enrollment,
root pin, epoch, seal, payload, input byte, request, reviewer, RP/origin,
UP/UV, ES256 and authenticator-profile checks: a live unused stored challenge
at `now` with clock uncertainty, a completed signed seal after the assertion,
and the current run link bound to the exact scope evidence.

#### Scenario: Stored challenge, time or current context drift
- **WHEN** the stored challenge nonce/session differs, its identifier is used,
  it expired at `now` within uncertainty, or the run link, revision, epoch,
  reviewer, root pin or signature differs
- **THEN** verification is denied without returning evidence.

#### Scenario: Returned expiry never outlives its inputs
- **WHEN** the run link expires, or `dispatched_at` plus the policy maximum
  native run age ends, before the stored challenge
- **THEN** the returned `expires_at` is at most each of those limits minus
  clock uncertainty
- **AND** an already elapsed run-link or maximum-run-age limit is denied as
  expired rather than returning past-expiry evidence.

#### Scenario: Authenticity of the context remains external
- **WHEN** verification succeeds
- **THEN** the evidence remains execution-disabled and requires reverification
- **AND** it does not claim authenticated context, native human origin,
  credential custody or durable consumption.
