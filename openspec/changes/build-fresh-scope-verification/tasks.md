## 1. Contract before implementation
- [x] 1.1 Specify the explicit fresh counter contract and fresh-only bindings.
- [x] 1.2 Document unchanged historical semantics and external prerequisites.

## 2. Bounded software
- [x] 2.1 Add internal keyword-only fresh mode to private `_scope`.
- [x] 2.2 Add and export read-only `verify_fresh_scope`.

## 3. Bounded proof
- [x] 3.1 Focused real ephemeral WebAuthn/JWS positive and drift tests.
- [x] 3.2 Historical cross-check and zero socket/model/authorize/enqueue/DB.
- [x] 3.3 Existing authority regressions in the same runner; ordinary D:
      source-hash-bound receipt and strict OpenSpec validation.

Evidence: the ordinary, editable, gitignored receipt under
`.build/fresh-scope-verifier-proof/` (`results-*.json`, logs, artifact
manifest and `run-proof.py`) binds the before/after SHA-256 of every owned and
referenced file, the explicit unittest module list, dependency pins, a
negative control that disables only the fresh-only bindings, strict OpenSpec
output and the unchanged root checkout. It is not an attestation.

## 3a. Review fix: returned expiry cap
- [x] 3a.1 Cap `fresh_scope` `expires_at` by run-link expiry and
      `dispatched_at + native_max_run_age_seconds`, each minus uncertainty,
      without changing historical `_evidence`.
- [x] 3a.2 One focused real-fixture case: both limits bind the returned
      expiry; elapsed limits deny as expired. Re-run new 10 + authority 24 +
      state 9 = 43 cases with a new timestamped receipt from
      `run-proof-expiry-fix.py`, whose targeted control restores the prior
      challenge-only cap and must fail the new case.

## 3b. Real-browser fix: Chromium clientDataJSON GREASE member
- [x] 3b.1 Allow only the exact optional `other_keys_can_be_added_here`
      constant in the fixed `client_data` grammar (`_schemas.py`).
- [x] 3b.2 Real-signed fresh scope, historical scope and consent cases:
      exact member accepted; bad/non-string/duplicate value, other unknown,
      `topOrigin`, `crossOrigin: true`, `tokenBinding` and unsigned byte
      flips denied. Re-run new 12 + authority 24 + state 9 = 45 cases with a
      new timestamped receipt from `run-proof-grease.py`, whose targeted
      control restores the prior grammar and must fail the acceptance case.

## 4. Outside this unit
- [x] 4.1 Independent review and explicit human software acceptance through
      [PR #29](https://github.com/Remc0000/Fabric-Delivery-OS/pull/29) on
      2026-11-30; predecessor-branch merge, with `main` integration separate.
- [ ] 4.2 Store integration under lock, durable counter/replay burn.
- [ ] 4.3 Authenticated current context/pins, initial credential bootstrap and
      enrollment issuance; live integration.
