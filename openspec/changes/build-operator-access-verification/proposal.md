# Bound delegated operator-token verification

## Why

WebAuthn/state signatures do not authenticate HTTP ingress or map a caller to
GitHub. A bounded server-side delegated-token primitive is needed before a
future reviewed operator service can enforce those independent boundaries.

## Changes

Add a separate lazy optional verifier for real RSA-signed Microsoft Entra v2
custom-API access tokens under explicitly supplied signing/policy pins.
Require exact tenant/issuer/API audience/client/immutable subject allowlist,
purpose-specific delegated scope, bounded snapshot/token time and byte grammar.
Return execution-disabled digest evidence only, with visible closed denials.

## Non-goals

No app registration, token acquisition/refresh, JWKS fetch/rotation, HTTPS or
browser session, CSRF/replay store, GitHub identity/role mapping, WebAuthn custody,
issuer/importer, grant conversion, live service or worker activation.

## Capabilities

### New Capabilities
- `operator-access-verification`: bound read-only delegated API-token evidence.

### Modified Capabilities
- None. Existing core/workload OIDC/authority/state APIs remain unchanged.
