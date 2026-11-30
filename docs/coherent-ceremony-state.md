# Coherent ceremony state: bounded schema 2

`fabric_delivery_ceremony_state.CeremonyStateStore` is a separate optional,
privileged, single-host local store. It is not an authenticated service, issuer,
enrollment statement, grant importer, installer or model tool. Existing
`AuthorityStateStore` schema 1 and its consent-only APIs retain their behavior.
Both stores use the same reviewed ordinary-file transaction/guard mechanism,
but have distinct schema/application/version/guard identities and never migrate
or adopt each other's files.

## Actual sequence

1. `prepare_enrollment(prototype)` validates the proposed profile/window and
   generates two independent CSPRNG nonces. It persists the exact ceremony
   before returning `PreparedEnrollment` and its creation challenge. Prototype
   nonces are replaced; configured assignment/session/identity remain assertions.
2. `prepare_enrollment_confirmation(ceremony_id, creation)` binds and stores one
   exact raw creation response before returning its confirmation challenge.
   Creation remains unattested. Signed inner bytes must never be normalized.
3. `consume_enrollment(ceremony_id, confirmation, now=...,
   clock_uncertainty_seconds=...)` independently re-verifies stored creation and
   the real creation-bound signature inside the write transaction. It burns the
   ceremony and persists the verified public key and **candidate** signed count.
   It creates no active credential counter or enrollment authority.
4. An externally operated enrollment root must separately produce a signed
   enrollment whose key, RP/origin, assignment, user handle and initial count
   match that candidate. `operator_ceremony_digest` must equal
   `SHA256(evidence.to_json().encode())` with the `sha256:` prefix, not a label or
   Boolean. Its creation time must follow the actual candidate verification.
   This store contains no signer and authenticates neither root custody nor
   the proposed operator identity.
5. `prepare_scope(ceremony_id, scope_payload, policy_jws=...,
   enrollment_jws=..., session_digest=..., expires_at=...)` persists a fresh
   scope nonce, exact payload, signed-record bytes and locked pre-count before
   presentation. It performs only inert structural/candidate matching: the
   proposed policy/enrollment are **not cryptographically accepted here**.
   No completed scope assertion, input seal, run link or OIDC data is fabricated
   to get through pre-dispatch preparation.
6. The external reviewed flow obtains the assertion, seals the exact input,
   dispatches/registers the exact run and constructs the authenticated current
   context. `consume_fresh_scope(challenge_id, scope_bundle, context)` then
   independently calls `verify_fresh_scope` inside `BEGIN IMMEDIATE`, using the
   actual candidate/credential pre-count and exact persisted challenge. Only
   complete valid signatures, roots, windows and the exact registered run can
   atomically establish/advance the active counter and committed predecessor.
   A stale sibling challenge cannot advance a newer counter.
7. The existing `prepare_execution` and `consume_execution` now have a private
   in-transaction predecessor check for schema 2. They require the exact
   locally committed scope package and its actual pre-count, reverify the
   historical scope chain, then mint/consume consent and advance the **same**
   credential counter. Schema 1's check remains a no-op and its historical
   bootstrap rules are unchanged.

Scope package identity includes exact policy/enrollment/seal JWS bytes, raw
scope evidence and exact input bytes. Retain these once; a different ECDSA
signature or JSON whitespace serialization is not the same durable package.

## Replay and failure semantics

Scope-specific challenge ID, canonical challenge digest and upload ID are
permanently burned for fresh verification. Scope/evidence/seal IDs and package
digests are also constrained uniquely in the local predecessor ledger. These
are not deleted or cleared to permit consent: historical verification is
explicitly verification of that spent predecessor, while fresh-only nonce
checks and consent authority-terminal IDs keep their separate meanings.
Caller-supplied terminal IDs are never removed. Consent's seven replay domains
retain their existing behavior.

One assignment and one request cannot be silently reissued with new nonces,
including after expiry, denial or consumption. Candidate credential/key aliases
cannot reset the counter. Epoch/key rotation, revocation, cold import of an
existing credential, legacy migration and recovery are unsupported.

Semantic consumption failures permanently deny the known challenge without
advancing its counter. Storage/commit/guard uncertainty quarantines the store;
never retry, refund, reset, adopt files or infer nonconsumption from no receipt.
`inspect_enrollment`, `inspect_scope` and inherited consent `inspect` expose
digest/count status only. A returned object is not authenticated authority.

## Hosting and boundaries

Only independently protected private ordinary local files on fixed D: are
supported. Exact retained store ID and database/guard identities, DELETE
journaling, FULL synchronization, strict schema and nondecreasing local clock
are enforced. This is one SQLite transaction, not atomicity with its companion
guard or registry/grant/spend/outbox files. Private ACLs, honest fsync,
power-loss/directory durability, current context and clock health remain host
prerequisites. Tests in a shared environment are not isolation proof.

All crypto remains lazy and uses the existing pinned `authority` extra.
Base/model/CLI paths do not import this store. Nothing issues a grant,
authenticates native click origin or operator custody, deploys a host, contacts
GitHub/Fabric/cloud, or activates a worker. Actual browser/hardware enrollment,
root pins, ingress, issuer/importer and human/live acceptance remain separate.

## Local evidence and reproduction

Thirty focused cases passed without failures/errors/skips: eight new state,
nine schema-1, nine enrollment/import and four actual Node/crypto transport
cases. Source hashes matched before/after; actual harness/log/report are
retained privately as ordinary evidence. The failed initial combined run
without `ENROLLMENT_NODE_EXE` is retained, not silently counted as proof.
Independent static review found no vulnerabilities or high-confidence
meaningful correctness defects; it did not execute tests or compare the base.
Human software acceptance and installed schema-2/live proof remain separate.

For a complete already-installed authority extra and a selected installed
Node executable (no downloads required), use the following from the checkout:

```powershell
$env:ENROLLMENT_NODE_EXE=(Get-Command node -CommandType Application).Source
$env:PYTHONPATH="$PWD\src;$PWD\tests"
$env:TEMP="$PWD\.build\test-temp"
$env:TMP=$env:TEMP
New-Item -ItemType Directory -Force $env:TEMP | Out-Null
& $AuthorityPython -B -m unittest test_ceremony_state test_authority_state `
    test_enrollment_verifier test_enrollment_transport_integration -v
```

`$AuthorityPython` must identify the independently verified local interpreter
and exact pinned `authority` extra. Missing Node is a visible test failure, not
a skip or a reason to install from an unapproved feed. Node is used only as a
synthetic module serializer; no browser/listener or real credential is invoked.
