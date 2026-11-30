# Fixed Entra public signing-key observation

`fabric_delivery_entra_keys.FixedEntraKeyClient` is an optional, explicit,
anonymous public-metadata observer for the existing
[delegated operator verifier](operator-access-verification.md). It supplies
the missing concrete key-acquisition boundary, not token acquisition, an
accepted policy, an app registration, operator admission or a grant.
Base/model/CLI paths and existing token verification are unchanged.

## Exact supported profile

Configure one canonical nonzero GUID tenant, never a tenant from a token or
an email/domain. Only commercial-cloud v2 URLs are supported:

```text
https://login.microsoftonline.com/<configured-guid>/v2.0/.well-known/openid-configuration
https://login.microsoftonline.com/<configured-guid>/discovery/v2.0/keys
```

`fetch_keys(tuple_of_exact_kids)` accepts one to eight distinct bounded key IDs.
It performs at most **metadata -> keys -> keys -> metadata** GETs.
The metadata issuer and `jwks_uri` must equal the configured fixed URLs;
returned URLs, JWT `jku`/`x5u`, appid queries, aliases, v1/common/organizations,
sovereign/CIAM hosts and custom signing keys are not followed or substituted.

Selected keys require distinct exact IDs and public RSA 2048-4096-bit,
65537-exponent pins, `use: sig`, RS256 (explicit or absent) and verify-only
operations (explicit or absent). Duplicate JSON/IDs, private key fields,
unsupported algorithms and malformed encodings refuse. Selected key issuer
must be the exact configured tenant issuer or Microsoft's literal
`https://login.microsoftonline.com/{tenantid}/v2.0` template, substituted only
with the configured GUID. Selected foreign-issuer keys are denied. Certificate/
thumbnail metadata is not trusted as a separate certificate chain/attestation;
the actual n/e public key and fixed TLS metadata are the acquisition boundary.

Selected public pins must match across both key reads; discovery bindings
must match across both document reads. This is selected consistency, not an
atomic key history, complete Microsoft revocation oracle or policy acceptance.
Nonselected rotation alone need not invalidate the selected key.

## HTTP, time and failures

Import is stdlib-only; constructing an explicit client lazily creates requests.
Only the fixed Microsoft HTTPS adapter is mounted, with zero retries,
`trust_env: false`, no ambient auth/default headers/proxy, verified TLS,
no redirects and cookies cleared before/after each call. No credentials are
sent or obtained. Close/context management refuses subsequent operations.

Raw JSON is bounded to 262,144 bytes, headers/counts and key IDs/numbers are
bounded, and relevant duplicate headers refuse. Single Content-Type/Date and
optional integer Age must pass conservative freshness limits. Each observation
expiry is capped by all four Date/Age ceilings minus configured uncertainty;
maximum key age is 300 seconds and uncertainty zero to five seconds.

Whole-operation integer clock checks require nondecreasing observations
strictly within 30 seconds; per-connect/read timeouts are 5/15 seconds.
These are **not hard cancellation** of a stalled read. An over-window response
is refused afterward, not accepted as timely. No error, stale/removed/changed
key or redirect uses a saved key, disk cache, retry or fallback. A separately
requested later observation starts new fixed reads; it is not silent recovery.
Errors are closed `entra_keys_*` codes without remote text, URLs or identifiers.

## Result and integration

`EntraKeySnapshot` carries the observed existing `OperatorSigningKey` tuple,
tenant/snapshot digests, creation time and bounded expiry. `to_json()` emits
digests/times/blockers only, not tenant/key IDs or key bytes; public pins remain
available explicitly to the trusted caller. `execution_enabled` is always false.
Constructed dataclasses/receipts are not authenticated provenance.

Only a reviewed protected host may use the actual newly obtained keys when
constructing its independently accepted `OperatorAccessPolicy`, preserving
tenant/API/browser/subject/scopes, conservative snapshot lifetime and clock
uncertainty. Never extend key expiry or infer policy/identity/GitHub mapping
from a matching kid. The unchanged token verifier independently validates
actual RSA signatures and complete delegated claims. A valid token still does
not prove transaction intent or WebAuthn/native authority.

## Evidence boundaries

Ten new synthetic response/freshness/issuer/drift/import cases and eight
unchanged operator cases passed with actual requests/urllib3 response objects
and real ephemeral RSA/JWT signatures, with HTTP mocked and no real socket.
No real Microsoft key fetch, person, registration, token acquisition, policy
acceptance, service listener, source record, model call or grant was exercised.
Source-boundary import children remain separate from installed proof.

Independent narrow static security review found no vulnerabilities in the
reviewed changes; no tests or live operations were executed by that reviewer.

Live policy/key/host/TLS/clock provenance, registration/consent, browser session/
CSRF, GitHub mapping, authenticator presence/custody, durable admission and
issuer/native AND WebAuthn integration still need actual acceptance/evidence.

Sources: [Microsoft access-token validation](https://learn.microsoft.com/en-us/entra/identity-platform/access-tokens#validate-tokens)
documents version-specific discovery, key issuer scoping, exact issuer matching,
`jwks_uri`, kid selection and custom signing-key exceptions;
[claim validation](https://learn.microsoft.com/en-us/entra/identity-platform/claims-validation)
documents audience/tenant/immutable subject requirements.
