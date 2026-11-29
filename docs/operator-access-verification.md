# Delegated operator API-token verification

`fabric_delivery_operator_access.verify_operator_access` is a read-only optional
server-side primitive for Microsoft Entra **v2 delegated access tokens for this
API**. It is not an ID-token/login client, token acquisition flow, JWKS resolver,
HTTP listener, identity mapper or grant issuer. No core/model/CLI path imports
it automatically.

The proposed protected `OperatorAccessPolicy` fixes one tenant, one API client
ID, one separate browser client ID, an explicit nonempty immutable `oid`
allowlist, externally authenticated DER RSA signing pins, four distinct
purpose scopes and a bounded current key/policy snapshot. There is no default
tenant, `common` authority, all-user membership or email/UPN identity fallback.

## Actual checks

The verifier bounds raw JWT and decoded pieces, rejects duplicate JSON keys,
invalid encodings and critical/URL key-selector headers, and verifies the exact
raw payload signature with pinned PyJWT 2.15.1/cryptography 50.0.2. Only RS256,
JWT type and canonical RSA 2048-4096-bit SPKI with an exact configured `kid`
are accepted; it follows no `jku`, `x5u`, `crit` or `b64` instruction.
An optional legacy `x5t` is bounded but is not a key source or trust anchor.

It then requires exact v2 version, tenant-specific issuer, API GUID audience,
tenant, browser `azp`, allowed canonical object ID, nonempty subject and the
required configured delegated `scp`. ID/app-only/v1 tokens and role-only
permissions are denied; optional `idtyp`, when present, must be `user`.
Display/group/role/opaque claims are not authority or a lookup instruction.
Additional Microsoft payload claims can exist; required security claims retain
strict types and bindings.

`iat`, `nbf`, `exp`, now and snapshot limits use actual integer types, not
Booleans/floats/coercion. Issued/not-before times must precede conservative
`now - uncertainty`; expiry, token age and snapshot must exceed
`now + uncertainty`. Returned expiry is capped by all three minus uncertainty.

Only purpose, required scope, policy/token/principal digests and bounded times
are returned. Principal identity is a domain-separated digest of `(tid, oid)`;
no email, username, raw token or raw object ID is rendered. Evidence always has
`execution_enabled: false`; constructing it does not authenticate anything.

## Required external boundaries

Policy/key provenance, a valid live API/browser app registration and consent,
authenticated JWKS acquisition/rotation, clock health, HTTPS/browser session,
CSRF/replay admission, GitHub identity/role mapping and transaction-bound
WebAuthn remain separately enforced by a reviewed privileged host. There is no
cookie, nonce session, token store, fetch, refresh, transport, signer or native
approval conversion here. Passing a valid bearer token proves neither the
human's transaction intent nor authenticator custody.

Do not pass Microsoft Graph/Fabric access tokens to this primitive; the API
audience must be this adopter's explicitly approved custom API GUID. Sovereign
cloud issuers, v1, multi-tenant tenants and arbitrary issuer URLs are unsupported
by this initial fixed commercial-cloud profile. Actual live acceptance is
unproved.

## Sources and local evidence

Microsoft guidance requires exact audience/tenant/subject/actor validation,
immutable `tid`/`oid` identity and delegated scopes, not email/UPN:

- [Validate claims](https://learn.microsoft.com/en-us/entra/identity-platform/claims-validation).
- [Access-token claims](https://learn.microsoft.com/en-us/entra/identity-platform/access-token-claims-reference).

Focused tests use real ephemeral RSA signatures and synthetic GUIDs/claims,
never live people/tokens. Missing dependencies are visible failures, not proof.
Use the existing verified `authority` extra; no new package or feed is required.
The initial URL-header test attempted to use a JWT helper that stripped `b64`.
Its failure was a fixture issue, not an accepted denial. The corrected fixture
signs the exact header bytes so the prohibited header is actually present.
