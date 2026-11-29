# Pinned subject and actor, not a bearer-to-grant shortcut

Use the existing exact optional PyJWT/cryptography dependencies lazily.
Explicit policy data fixes one commercial-cloud tenant-specific v2 issuer,
custom API audience GUID, distinct browser client GUID, nonempty canonical
object-ID allowlist, up to eight public RSA SPKI pins and four distinct scope
names for enrollment/scope/confirmation/cancellation. This proposed policy and
its typed objects do not authenticate their loader or pins.

Bounds/strict base64url/duplicate JSON parsing precede signature work. Exact
RS256/JWT/kid pin selection cannot follow URLs, `crit`, `b64` or arbitrary
algorithm instructions. Original signed payload bytes are verified; claims are
only used afterward. Opaque/additional Microsoft payload claims are ignored,
not rejected by a guessed complete-token template.

Require delegated `scp`, not application `roles`; optional `idtyp` is user.
Match immutable tenant/oid and exact audience/actor/issuer, not mutable names.
Integer-only time checks conservatively cap evidence by expiration, token age
and snapshot minus bounded uncertainty. Digest-only non-authority output keeps
raw identity/token out of reports.

No live metadata, key resolver, session, replay storage, identity mapper or
signer is supplied. Real-key provenance/live registration and all later human/
GitHub/WebAuthn/host gates remain explicit. Synthetic actual signatures and
boundary cases provide local correctness evidence only.
