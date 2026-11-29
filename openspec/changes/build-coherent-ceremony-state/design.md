# Coherent state without fabricated completed context

Use `CeremonyStateStore`, a separately identified schema-2 subclass of the
ordinary-file consent-state transaction mechanism. Fixed class-level schema,
application, version and guard bytes are implementation constants, not host
configuration inputs. Schema 1 retains its exact SQL/application/guard bytes.
No migration/adoption is provided.

Persist two store-generated enrollment nonces before presentation; bind exact
creation bytes before confirmation. Full registration/authentication checks run
again inside the locked consumption transaction. Keep its signed count as an
inactive candidate, not a current-state or authenticated enrollment claim.

Scope preparation requires the candidate's exact key/count/assignment and the
matching declared signed enrollment/evidence digest, but does not claim root
verification or invent the future run/OIDC/seal. Persist exact proposed payload,
policy/enrollment JWS bytes, nonce and pre-count. Complete root-pinned fresh
verification after exact dispatch/run registration performs the first active
counter establishment or subsequent monotonic advance atomically.

Store unique scope/seal/evidence/package predecessor identifiers. Burn the
fresh-only challenge/digest/upload replay domains separately from existing
authority-terminal domains. Historical consent re-verifies its exact spent
predecessor; no terminal IDs are cleared or removed. Private hooks run inside
the same inherited consent write transaction before any counter/nonce writes
and during consumption, while schema 1 retains a no-op.

Permanent semantic denial burns a known challenge, with no count advance.
The existing conservative fixed-size fsynced guard quarantines any uncertain
storage/commit outcome. Reuse the single-host filesystem/clock constraints;
never claim multi-file atomicity, dedicated isolation, host ACL or power-loss
proof. No generic verifier callbacks, signers, model-facing authority APIs,
grant writes, transport or recovery are added.
