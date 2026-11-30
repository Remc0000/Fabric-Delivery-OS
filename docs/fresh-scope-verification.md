# Fresh scope verification — bounded software contract

This optional unit1 addition verifies a NEW signed scope assertion against a
caller-locked stored credential counter. It is read-only: it performs no state
or database write, no counter persistence, no replay burn and no grant,
issuance, import, service or live operation. Change record:
`openspec/changes/build-fresh-scope-verification`.

## Why a separate contract

`verify_scope` reverifies a completed historical scope package. It verifies
the assertion against `prior_scope_sign_count` and then requires the verified
counter to be `<= current_sign_count`. A store that holds counter `k` and
receives a new assertion `n > k` cannot pass `current_sign_count = k` to it,
and must not invent `current_sign_count = n` from the untrusted assertion.
`verify_scope` and `verify_authority` are unchanged and still deny that case.

## Interface

```python
from fabric_delivery_authority import verify_fresh_scope

evidence = verify_fresh_scope(bundle, context)  # ScopeVerificationBundle, AuthorityContext
```

Returns execution-disabled `AuthorityEvidence` with `kind == "fresh_scope"`,
`new_sign_count == n`, `requires_reverification == True` and the unchanged
fixed `execution_blockers`. Denials are the existing sanitized
`AuthorityDenied` reasons; no input, key, URL or library error is exposed.

## Contract

1. **Locked pre-counter.** `context.prior_scope_sign_count` and
   `context.current_sign_count` MUST both equal the caller's locked stored
   counter `k` (`authority_counter_denied` otherwise). The shared enrollment
   rule `initial_sign_count <= k` still applies.
2. **Actual assertion.** The existing pinned py_webauthn verification runs
   against `credential_current_sign_count = k`, with exact stored challenge
   bytes, credential ID, user handle, COSE ES256 key, RP ID, origin, required
   UP+UV, no BE/BS/AT/ED flags, single-device profile and original client data
   bytes. The verified counter MUST satisfy `n > k`; zero-counter
   authenticators are denied.
3. **Shared chain.** All historical checks apply unchanged: root-pinned
   ES256 JWS policy, enrollment and input seal with canonical headers/payloads;
   current policy/enrollment digests and epochs; key pins; acceptance refs;
   budget; reviewer ID; registry request including issue revision; exact
   scope payload and evidence; exact input bytes and digests; used IDs;
   signed time windows with clock uncertainty.
4. **Fresh-only bindings.**
   * Stored challenge live at `now`: `created_at <= now - u` and
     `now + u < expires_at` (historical mode accepts an expired challenge).
   * `challenge_id`, canonical challenge digest and scope `upload_id` absent
     from `used_ids`.
   * Completed signed package: `challenge.created_at <= evidence.verified_at <=
     seal.created_at <= run.dispatched_at <= run.registered_at <= now - u`.
     A pending unsigned scope cannot pass; the seal is verified after the
     assertion it binds.
   * Current run link: request ID, registry and manifest digests, exact scope
     evidence digest and control workflow digest, unexpired.
   * Evidence expiry is capped by the challenge expiry, the run-link expiry
     and `dispatched_at + native_max_run_age_seconds`, each minus
     uncertainty; an already elapsed limit is denied as expired.
5. **Mode selection.** Only `verify_fresh_scope` sets the private keyword-only
   `fresh=True` Boolean; no record, context or JSON field selects it.
6. **Browser clientDataJSON compatibility (all assertion paths).** Chromium
   (Chrome/Edge) randomly adds the signed member
   `"other_keys_can_be_added_here": "do not compare clientDataJSON against a
   template. See https://goo.gl/yabPex"` to `clientDataJSON` (see
   `components/webauthn/core/browser/client_data_json.cc`). An operator page
   cannot strip it without invalidating the signature. The fixed
   `client_data` grammar therefore tolerates exactly this optional key with
   exactly this string value. `type`, `challenge`, `origin` and optional
   `crossOrigin: false` remain required as before; `topOrigin`,
   `crossOrigin: true`, `tokenBinding`, any other unknown member, duplicate
   members or any other value are still denied, and the original signed bytes
   are verified without re-serialization. This applies equally to historical
   scope and consent assertions; their counter semantics are unchanged.

## Caller obligations (future store; not implemented here)

A future store must call this while holding its write lock, supply its own
durable stored counter as `k`, then atomically persist `n` and burn the
challenge and identifiers. This unit does none of that. Because the shared
`AuthorityContext` requires a run link and OIDC windows, the fresh contract
applies at the execution-preparation join, not before dispatch.

## Unproven and out of scope

Authenticity of the current context, key pins, clock, stored counter and
stored challenge; initial credential bootstrap/registration; actual
enrollment custody; native human click origin; bypass enforcement; durable
replay burn; isolation; and any live flow. The state package still denies
fresh scope consumption; this function alone enables no scope DB or live flow.
