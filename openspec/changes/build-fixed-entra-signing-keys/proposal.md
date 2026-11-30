## Why

The delegated operator verifier requires external RSA pins but has no concrete
bounded Microsoft key-acquisition boundary. Add that missing read-only adapter,
without changing token verification or treating public metadata as admission.

## What Changes

- Optional explicit GUID-tenant commercial v2 OIDC/JWKS client.
- Fixed anonymous TLS GETs, bounded freshness/time/body, selected key and issuer
  consistency, and existing strict parsing/OperatorSigningKey reuse.
- Synthetic HTTP and real RSA/token integration, operator guide and exact
  installed evidence. No token acquisition, registration, grants or activation.

## Capabilities

### New Capabilities
- `fixed-entra-signing-keys`: bounded public key observation for the existing operator verifier.

### Modified Capabilities
None. Existing operator/core/CLI and authority APIs remain unchanged.

## Impact

New optional package/test/docs only; uses existing github/authority extras.
Human implementation review and authentic host/clock/policy/session/identity/
WebAuthn/issuer/live acceptance remain separate.
