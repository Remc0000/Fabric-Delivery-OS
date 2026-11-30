# Bounded fresh scope verification

## Why
Unit1 `verify_scope` reverifies a completed historical scope package: it checks
the actual assertion against `prior_scope_sign_count` and then requires the
resulting counter to be at most `context.current_sign_count`. A future local
store that holds a credential counter `k` under lock and receives a NEW scope
assertion `n > k` therefore cannot use it: supplying the actual current `k`
denies, and manufacturing a post-assertion "current" counter from untrusted
input would defeat the check. A separate explicit fresh contract is required.

## What Changes
- New public read-only `verify_fresh_scope(bundle, context)` in the optional
  `fabric_delivery_authority` package. It requires the caller's locked
  pre-assertion counter to equal BOTH `prior_scope_sign_count` and
  `current_sign_count` (`k`), verifies the actual WebAuthn assertion against
  `k`, and requires the verified counter `n > k`.
- Internal keyword-only `fresh` mode of the private `_scope` verifier, set only
  by this entrypoint. Historical default, `verify_scope`, `verify_authority`,
  all shared context/record checks and existing denials stay unchanged.
- Additional fresh-only bindings: live stored challenge at `now` including clock
  uncertainty, unused challenge identifiers, completed signed seal after the
  assertion, and the current run link bound to the exact scope evidence.
- Focused real-ephemeral-key tests, guide and this change.

## Capabilities
### New Capabilities
- `fresh-scope-verification`: read-only fresh scope assertion verification
  against a locked pre-assertion counter.

### Modified Capabilities
None. Historical scope/authority semantics and APIs are preserved.

## Impact
Two unit1 source files (`_verifier.py`, `__init__.py` export), one new test
module, one guide and this change. No state, store, issuer, importer, service,
CLI, enrollment, schema, dependency or root-document change. The new function
does not enable scope consumption in the state package, a DB write, a grant or
any live flow.
