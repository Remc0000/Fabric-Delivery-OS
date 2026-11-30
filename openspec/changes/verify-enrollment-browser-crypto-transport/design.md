## Context

The example codec normalizes outer JSON only. The enrollment verifier accepts
unattested fmt:none creation followed by a fresh ES256 confirmation bound to the
exact raw creation response. The creation counter is untrusted; signed current
confirmation evidence must exceed zero and the supplied creation counter.

## Decisions

Reuse the existing synthetic fixture for CBOR, COSE, client data and real P-256
signatures. Invoke only the example module's serializers in a fixed inline
Node helper, with reconstructed ArrayBuffers and inert outer browser metadata.
Serialize creation once and retain stdout bytes unchanged for the confirmation
challenge and verification. Preserve and compare every opaque buffer and closed
transport shape. Both client responses include the exact known Chromium
`other_keys_can_be_added_here` value.

Require an explicitly configured installed Node executable (>=18), fail on missing
tools/dependencies rather than skip, and allowlist the child environment without
credentials or Node hooks. Keep helper cwd and caches/temp on D:. Guard Python
network/model/grant/dispatch entry points and Node network/browser entry points.
The subprocess is a deliberate serializer helper, not a network operation or
security-isolation claim.

Test acceptance with counters 0->1 and 5->6, raw creation re-spacing and wrong
confirmation challenge refusal, unresigned client-byte/authenticator-data edits,
and real signed zero/equal/decreasing counter denial. Retain an ordinary private
pre-run hash/command manifest, logs and structured results, never signed evidence.

## Non-goals and remaining gates

No hardware or real-browser proof, credential custody, authentic operator,
root pin, initial counter state, authenticated ingress, issuance, grant or live
installation acceptance. Synthetic key-possession evidence is read-only and
execution-disabled. This shared host is not a dedicated security sandbox.
