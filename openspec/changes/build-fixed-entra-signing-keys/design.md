## Decisions

Use exact caller-installed canonical GUID tenant and fixed commercial
`login.microsoftonline.com` v2 discovery/keys URLs. Never derive a URL or
tenant from a bearer token, metadata, key selector, common/organizations,
custom claims-mapping appid or arbitrary issuer.

Perform at most metadata -> keys -> keys -> metadata GETs. Require unchanged
selected kid/RSA SPKI/effective issuer and metadata issuer/jwks binding.
Nonselected foreign-issuer keys cannot be selected; the literal Microsoft
`{tenantid}` issuer template is substituted only with the configured GUID.
This detects selected drift, not an atomic key history or revocation oracle.

Re-use existing operator GUID, canonical/base64/strict JSON and public pin
types. Only current strong RSA/RS256 verification keys; no key URLs, private
components or symmetric/algorithm negotiation. Certificate/thumbnail metadata
is not an additional trust anchor or attestation.

Actual requests session: fixed TLS/no credentials/proxy/env/cookies/redirect/
retries/cache/fallback. Require single Date/content-type, bounded Age, body,
raw headers and conservative current Date/Age expiry. Check total 30-second
wall-clock observations before/after calls and chunks; 5/15 timeouts are not
hard cancellation. Expiry is capped by every selected metadata response.

Returned observations contain supplied public pins and digests, not an
authenticated policy, bearer identity or grant. A forged DTO is not authority.
Keep default imports lazy and base/model/CLI unwired. Live use requires separate
reviewed host/policy/context and acceptance; no real key fetch occurs in tests.
