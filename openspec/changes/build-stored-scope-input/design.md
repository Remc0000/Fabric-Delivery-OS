## Privileged read-only composition

Accept only exact typed original store/reference/bundle/context inputs. Clone
immutable declarations before calling clock/provider or storage operations.
Re-read actual bytes under the existing guarded reference/snapshot checks;
the caller's bundle bytes must already equal them.

Invoke the existing complete historical `verify_scope`; do not implement
signature/counter/schema logic again and never accept an evidence DTO instead.
Only after successful verification extract the same immutable seal's record
with existing strict helpers. Bind object/request/digest/size exactly; require
the object frozen before the seal and the seal deadline inside object lifetime.

Observe integer monotonic current clock exactly matching context.now at entry.
After verification/storage re-read, require current time still inside both
scope evidence and snapshot/object conservative expiry, at most 30 seconds.
These observations are not hard cancellation, healthy clock attestation or
an atomic join with live authority/counter/grant state.

Return private bytes plus execution-disabled digest-only evidence requiring
independent re-verification/fresh consumption. No raw bytes in JSON receipts.
Historical assertion checks do not spend a fresh ceremony or authorize a job.

No network/SDK/model acquisition or ledger writes; missing optional crypto
fails visibly through the existing verifier. Preserve host/private-data gates.
