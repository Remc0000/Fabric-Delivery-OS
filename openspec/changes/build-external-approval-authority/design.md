## Scope and trust

This first unit is read-only library verification, not an authentication service,
enrollment ceremony, issuer, grant store or importer. It must never return an
`ApprovalBinding`. All original evidence conversions remain unsupported.

Independent private confirmation supplements native review; it does not prove
who used GitHub credentials for the earlier review. Operator-signed enrollment
and bypass-assurance statements authenticate the operator's statements, not
hardware custody or historical platform enforcement. Missing actual pins and
current authoritative state deny. Caller objects and verified booleans do not
establish that state; the future privileged integration must authenticate its
source, store challenges/revocations/counters durably and independently verify
again before any grant-store operation.

## Limited APIs

The new package's base import is standard-library-only. Explicit verification
loads the separately pinned WebAuthn, PyJWT and cryptography dependencies.

| API | Contract |
|---|---|
| `parse_record(kind, raw)` | Strict bounded UTF-8 JSON to immutable canonical record bytes/digest; parsing alone is not verification. |
| `AuthorityKeyPin` | Exact purpose/key ID/issuer/SPKI public key pin, scoped by current root context. No private key or key URL. |
| `AuthorityContext` | Explicit current root pins, policy/enrollment epoch, current request, native/run/join and budget references, challenge/counter/revocation snapshot and trusted time; not a JSON authentication shortcut. |
| `verify_policy`, `verify_enrollment` | Verify exact versioned schemas and root-pinned ES256 JWS, current epoch/role/assurance/expiry and expected route. Evidence only. |
| `verify_scope` | Verify signed input seal, exact scope and enrollment/root policies, actual prompt bytes, exact issued scope challenge and WebAuthn signature; no admission/register/freeze. |
| `verify_authority` | Reverify policy/enrollment/scope/input chain, signed authority/observer context, exact transaction and WebAuthn assertion, current challenge/counter/replay/time bounds. No grant/import. |
| `AuthorityEvidence` | Frozen digest/time/counter references, fixed execution-disabled and reverify-required output; cannot convert to approval. |
| `AuthorityDenied.reason` | Closed sanitized code only. |

Exact signatures, all context fields, signed-envelope timestamps, pin purposes,
supported grammar and dependency hashes are documented in
`docs/external-approval-authority.md`; exhaustive record fields/types are the
fixed `SCHEMAS` in `_schemas.py`. No polymorphic callback verifier or generic
JWS signing/verification endpoint is exposed.

## Strict records and cryptographic profile

Version 1 covers signed authority policy, operator enrollment, private input
seal/scope evidence, issued challenge, native run link, explicit assurance
versions, observer verification receipt and execution authority package.
Every nested record has exact keys and bounded primitive types; use the core's
canonical sorted-key ASCII-escaped JSON and SHA-256 identifier format, not a
claim of RFC8785. Full existing manifest/issue bytes and exact input bytes are
bound. New records contain only explicit private parameters; no public examples
of installation records or grants.

JWS uses ES256/P-256 only, strict canonical base64url/header/payload, exact
purpose/issuer/audience/key pins and schema. No embedded JWK, algorithm
negotiation, unsigned token or token-provided key URL. Cryptographic validity
alone never satisfies transaction binding or role.

WebAuthn uses the actual reviewed library's authentication verifier. A bounded
pre-parser enforces raw client-data JSON, exact ES256 COSE key form and bounded
CBOR before library parsing; it is not a custom signature/WebAuthn verifier.
Verify original signed bytes, exact challenge/domain/nonce/payload, origin/RP,
type, UP/UV, credential ownership/userHandle, single-device non-backed-up
profile, strictly increasing counter and current enrollment epoch. Registration
and manufacturer-attestation ceremonies are out of scope; signed operator
records do not synthesize them.

## Current context and temporal binding

Verification requires the externally authenticated current snapshot, including
unused expected challenge/decision/request/run-gate/token references and current
counter/revocation state. Snapshot authenticity is a future integration
responsibility, not something this library can infer from JSON or callbacks.
Signed policy/enrollment/evidence roots and complete cross-record binding are
mandatory even with supplied context.

Challenges last at most two minutes. Execution confirmation-to-verification
lasts at most one minute, further limited by all request/policy/enrollment/input/
scope/native/OIDC/budget/observation not-after bounds and current context.
Completed scope authority has its own accepted request lifetime; its assertion
was verified within the original scope challenge window. No native click time
is invented. The context's current time and historical confirmation time are
distinct and must be sane. Unknown/reused/expired/revoked context denies.

This library **checks** a supplied fresh unused snapshot; it does not atomically
burn it or persist counters. Repeated calls with the same unchanged snapshot are
not durable replay protection. Later integration must serialize fresh reads,
intent/burn and re-verification; this unit never claims single-use execution.

All four current public pins are canonical P-256 keys. Reviewer, root/issuer/
observer and transport keys cannot cross roles. Signed envelope creation and
expiry exactly match the corresponding record timestamps. Actual join/OIDC
ceilings, native/OIDC age limits, execution-challenge expiry and an independently
installed absolute stop boundary cap authority expiry. Current windows contain
the full accepted clock-uncertainty interval; evidence additionally expires with
the fresh snapshot. A signed rejection returns explicit rejection evidence only.

## Dependencies and evidence

Review upstream documentation and actual protected-feed wheels before pinning
the authority extra. Record wheel hashes and reviewed verification paths in the
guide. No public-feed fallback, sdists, dependency URL execution or credentials.
Use disposable in-memory synthetic keys and D: test/cache locations.

Tests must run actual signed positive fixtures and substantive cryptographic,
binding, malformed/oversized JSON/CBOR, freshness, replay-snapshot and isolation
denials. No real state fixtures or hardware claims. Preserve SDK-free core/base
imports and existing CLIs; future authenticated ingress/dispatch/importer and
durable challenge service remain separately scoped.
