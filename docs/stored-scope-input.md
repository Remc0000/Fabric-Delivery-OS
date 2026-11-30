# Stored historical scope input

The optional `fabric_delivery_scope_input.read_stored_scope` concretely joins
the existing historical signed-scope verifier to actual immutable private input
objects. Matching signed digests alone did not prove which storage UUID held
those bytes. This reader checks both without changing the verifier or stores.
It is trusted-host-only, read-only and still awaiting human/live acceptance.

```python
from fabric_delivery_scope_input import read_stored_scope

result = read_stored_scope(
    protected_input_store, original_reference, original_scope_bundle,
    current_authenticated_context,
)
# Bytes stay private. This result is not permission to invoke a model or worker.
private_input = result.input_bytes
```

The store must already be opened with its exact independently retained store,
file and last-successful snapshot pins. Supply the original full signed policy,
enrollment, input-seal and scope evidence/bytes, plus the actual current context
and public pins. Constructed `AuthorityEvidence`, dictionaries and authenticity
flags cannot replace that chain. Input/reference/bundle/context/key declarations
are cloned before trusted clock callbacks; that does not authenticate them.

The reader requires actual integer entry time equal to `context.now`, reads
under existing guarded input checks, and requires bundle bytes already equal
the actual stored bytes. It calls unchanged `verify_scope`, then extracts only
the same verified immutable seal using the existing strict helper. Seal digest,
storage UUID, request UUID, input digest and size must bind exactly to the
original reference. Storage creation must precede the seal; the seal's expiry
must be contained in the object's lifetime.

It re-reads the protected object after cryptographic verification and refuses
changed bytes or catalog snapshot. Final time must not regress or exceed
30 seconds, and must remain strictly inside object, scope and context-snapshot
deadlines with the configured uncertainty. These observations do not implement
hard cancellation or prove trustworthy clocks. The optional explicit clock
provider is a trusted-host dependency, not an authentication override.

The result contains private raw bytes and inert evidence; JSON omits those bytes,
retains digest/length/snapshot references and is always execution-disabled/
requires-reverification. It is **historical** verification, not a fresh scope
counter transition, grant, admission or issuer. Any actual fresh scope/consent
consumption must independently reverify the original full chain under its own
durable lock; this read is not atomic with ceremony/registry/other ledgers.
No ledger write, upload/source acquisition, network, signer, model, CLI or
live-service activation is supplied.

Install the existing optional authority dependencies for explicit verification.
Base imports remain lazy; missing crypto fails visibly rather than accepting
unverified metadata. Actual keys, current context/clock/ingress, protected
snapshot receipt handling, authentic human custody/native policy and host ACLs/
isolation/durability remain independent prerequisites. Keep bytes, tokens,
configuration, references and detailed receipts out of public/model logs.

Ten focused synthetic cases passed with zero failures/errors/skips and five
zero parent socket/grant/freeze/enqueue/model guards. Actual ephemeral signatures
prove that a valid seal with the wrong storage UUID or object time window is
rejected by this join even when the existing historical verifier alone accepts
its cryptography. Tests also cover wrong bytes/DTOs/signature, entry/return
clock, verification-time storage/catalog drift, cloned declarations and
quarantine refusal. Disposable local object writes are intentional, not zero
persistence; no real private records or live authority are exercised.
Independent static security review found no vulnerabilities in the reviewed
changes. Exact frozen code `e68a537b1ecef354dddd0b51d4b35cf59ed8eec2`
was separately built/installed in a fresh ordinary CPython 3.14.10 venv using
38 verified compatible cached vendor wheels, no new package acquisition.
Whole-wheel SHA-256:
`94526bfcddbfee3cd7c53c19fdda8e35a688a3f5d42de3836f22200a3c9333c8`.

The frozen public verification runner passed **612 cases/43 test modules**,
zero failures/errors/skips; all **52 Python files/12 packages/57 RECORD entries**
matched and remained unchanged with matching installed paths. Full report
SHA-256:
`cd1469658dd05a8aaac1330d1e179deefe05054e98d2e7e7f9c6295a073c20f6`.
Parent observed nine permitted loopback connects and zero DNS/outbound;
full-suite synthetic grant/model APIs and frozen source/script/Node children
remain distinct, not an aggregate zero-effect sandbox. Whole-wheel/all-package
binding covers optional packages; core-only snapshot digests do not.

A separate actual installed isolated import opened zero sockets and loaded
no HTTP, crypto or model SDK packages. Source/harness/log/import/proof receipts
remain private on D:. Later documentation heads are not substitutions for this
tested frozen code. These software checks do not clear human review, genuine
context/identity/clock/host/snapshot receipts, fresh consumption or live gates.
