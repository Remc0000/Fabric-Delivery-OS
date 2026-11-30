## ADDED Requirements

### Requirement: Exact delegated subject and actor
The verifier SHALL accept only a bounded RSA-signed v2 token for the explicitly
configured custom API, tenant-specific issuer, tenant, browser actor and allowed
immutable object ID with the selected purpose's delegated scope. It SHALL not
infer permissions from display names, groups, role-only or app-only tokens.

#### Scenario: Valid synthetic delegated signature
- **WHEN** all actual signature, subject, actor, audience and scope checks pass
- **THEN** only bounded digest evidence with execution disabled SHALL return

### Requirement: Fixed signing and parsing boundaries
The verifier SHALL use exact supplied canonical RSA pins and RS256, preserve
raw signed bytes, bound encodings/JSON and deny duplicate keys, algorithm
substitution and URL/critical key-selection instructions without network calls.

#### Scenario: Header attempts external key selection
- **WHEN** a signed token contains jku, x5u, crit or b64 instructions
- **THEN** the verifier SHALL deny it without resolving or trusting that header

### Requirement: Conservative current window
The verifier SHALL require integer-only current/token/snapshot times and
conservatively cap validity by expiry, token age and snapshot with bounded
uncertainty. It SHALL not coerce Boolean/string/float time fields or refresh
policy/current state.

#### Scenario: Expiry reaches uncertainty boundary
- **WHEN** now plus uncertainty reaches any effective expiry
- **THEN** a visible closed expiry denial SHALL return instead of evidence

### Requirement: No live admission or execution authority
The primitive SHALL remain optional and lazy, with no token/JWKS acquisition,
service, session, replay store, GitHub mapping, grant/state write or model call.
Typed policy/evidence SHALL not authenticate policy/key/clock provenance,
human intent, WebAuthn custody or a complete live ingress.

#### Scenario: Passing evidence is presented as authority
- **WHEN** a caller obtains valid token evidence
- **THEN** execution SHALL remain disabled and all independent live/session/
  identity/transaction gates SHALL remain required
