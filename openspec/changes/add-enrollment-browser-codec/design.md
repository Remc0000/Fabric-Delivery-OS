## Context

Creation and confirmation use different closed response shapes. Browser
metadata can be omitted from the outer JSON, but clientDataJSON, attestation,
authenticator data and signature bytes remain opaque.

## Goals / Non-Goals

Preserve signed bytes and fail explicitly for unsupported bounds/extensions.
Do not initiate ceremonies, validate cryptographic evidence, authenticate a
session or claim key custody, hardware, counter state or enrollment authority.

## Decisions

Return a JSON string, not a mutable record. Preserve the creation string once
the server has derived its confirmation challenge from those exact bytes.
Use canonical unpadded base64url and the enrollment verifier's byte bounds.
Require the selected profile's non-null user handle; the operator must use a
discoverable credential. Server origin/flags/crypto checks remain independent.

## Risks / Trade-offs

Only the current strict profile is supported. Default browser extensions or
counterless/synced authenticators may still be rejected by the server. These
pure codec tests are not real browser or hardware acceptance.

## Migration Plan

No migration or live activation. Independently review before operator use.

## Open Questions

Real authenticated operator hosting and ceremony acceptance remain gated.
