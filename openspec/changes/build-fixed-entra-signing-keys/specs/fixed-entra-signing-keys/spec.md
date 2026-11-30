## ADDED Requirements

### Requirement: Exact anonymous Microsoft endpoints
The optional client SHALL accept one explicit canonical nonzero GUID tenant
and at most eight distinct bounded key IDs. It SHALL issue only fixed
commercial v2 metadata/keys GETs and SHALL reject ambient credentials, proxies,
cookies, redirects, retries, token-directed URLs, aliases and custom appid.

#### Scenario: Untrusted issuer or key endpoint
- **WHEN** returned issuer/jwks URI differs from the fixed tenant binding
- **THEN** the client refuses without following that URI or returning keys.

### Requirement: Bounded fresh selected key observation
The client SHALL require bounded raw JSON/headers/Date/Age and conservative
time windows, and SHALL match selected strong RSA kid/SPKI/effective key issuer
across two reads and discovery bindings across two reads. It SHALL reuse the
existing operator pin/parser primitives and reject duplicate IDs/JSON, private
key material, unsupported algorithms and selected foreign issuers.

#### Scenario: Rotation, stale response or ambiguity
- **WHEN** a selected key disappears/changes, freshness fails or a read fails
- **THEN** no prior key, retry, fallback, saved cache or observation is returned.

### Requirement: No authority or automatic integration
The result SHALL remain execution-disabled and SHALL NOT acquire tokens,
register apps, admit a browser/operator, map GitHub identity, enroll keys, issue
grants, change base/CLI APIs or activate agents. Concrete TLS observations and
synthetic signatures SHALL NOT be labeled authentic live policy or acceptance.

#### Scenario: Synthetic keys verify a token
- **WHEN** a synthetic response supplies a real RSA key used by the unchanged token verifier
- **THEN** only bounded execution-disabled evidence is produced and all external gates remain.
