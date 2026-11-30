# Exact bounded design

The contract is `docs/fresh-scope-verification.md`, written before
implementation.

## Entrypoint and mode
`verify_fresh_scope(bundle: ScopeVerificationBundle, context: AuthorityContext)
-> AuthorityEvidence` reuses the existing strict `_context`, `_policy`,
`_enrollment`, `_signed`, `_cose` and `_assertion` code paths (pinned PyJWT
ES256 JWS, py_webauthn verification, canonical bytes, closed schemas,
dependency pins, sanitized denials). It calls the private
`_scope(..., fresh=True)`; `verify_scope` and `_authority` keep calling the
historical default. `fresh` is a keyword-only internal Python Boolean that is
type-checked; it is never read from a record, context field or JSON input.

## Counter contract
Fresh mode requires `context.prior_scope_sign_count ==
context.current_sign_count` (`k`, the caller's locked stored counter) before
cryptographic verification. The shared enrollment check
`initial_sign_count <= k` still applies. The assertion is verified with
`credential_current_sign_count=k`; the library and existing profile checks
deny `n <= k` (including zero-counter authenticators). Fresh mode then
requires `n > context.current_sign_count` instead of the historical
`n <= context.current_sign_count`. No counter is derived from the assertion,
enrollment or caller-supplied post-count.

## Additional fresh-only bindings
- The exact stored scope challenge is live at `now` with clock uncertainty:
  `created_at <= now - u` and `now + u < expires_at`. Historical mode accepts
  an expired challenge because it reverifies a completed past ceremony.
- `challenge_id`, the canonical challenge digest and the scope `upload_id` are
  absent from `used_ids`.
- Completed package only: `challenge.created_at <= evidence.verified_at <=
  seal.created_at <= run.dispatched_at <= run.registered_at <= now - u`, and
  the input seal signature, scope evidence digest and exact input bytes are
  verified as in historical mode. A pending unsigned scope cannot pass.
- The current run link binds the request ID, registry/manifest digests, exact
  scope evidence digest and control workflow digest, and is unexpired.
- Evidence kind `fresh_scope`; expiry is additionally capped by the challenge
  expiry, the run-link expiry and `run.dispatched_at +
  policy.native_max_run_age_seconds`, each minus uncertainty. Historical
  `_evidence` capping is unchanged.

## Browser clientDataJSON compatibility
Chromium randomly includes the signed GREASE member
`other_keys_can_be_added_here` with the fixed value `do not compare
clientDataJSON against a template. See https://goo.gl/yabPex`. Rejecting all
unknown members would fail real Chrome/Edge scope and consent assertions at
random, and the raw signed bytes cannot be rewritten. The shared fixed
`client_data` grammar adds exactly this optional key as a constant; no
general unknown-member acceptance, profile relaxation or re-serialization is
introduced. Historical counter semantics are unchanged, although historical
verification now accepts this one additional known, signed, non-semantic
member.

## Consequence of reusing the shared context
`AuthorityContext` and `_policy` require a current run link and OIDC/joined
observation windows. Fresh verification therefore applies at the point where
the run already exists (the state package's execution-preparation join), not
before dispatch. A pre-dispatch fresh scope contract would need a different
context and is not implemented here.

## Non-goals
No state/DB write, store integration, counter persistence, replay burn,
issuer, grant, importer, service, initial credential bootstrap, enrollment
issuance or record/context flag addition (the only grammar change is the exact
Chromium clientDataJSON constant above). Current context, pins, clock and stored
counter authenticity remain external host prerequisites.
