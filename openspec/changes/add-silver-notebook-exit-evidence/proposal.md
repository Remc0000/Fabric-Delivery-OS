## Why

The unchanged legacy generated load/validation notebooks do not expose their
successful fixed entrypoint returns through an explicit notebook exit. Executor
Completed status and printed output are not closed independent evidence.
The human selected a new immutable public generator interface, not modification
or re-signing of existing frozen releases or activation of the blocked private v1.

## What Changes

- Add a final generated execution cell that calls exactly one fixed load or
  independent validation entrypoint and exits only after its successful return.
- Define bounded closed stage/batch/selected-table-count JSON. Load reports only
  worker return and still requires independently submitted validation.
- Retain the actual fixed validator dictionary after exact typed shape checks.
- Preserve worker bytes/APIs, existing policies and runtime/Lakehouse checks.
- Add executable synthetic wrapper/error tests and the bounded Silver guide.

## Capabilities

### New Capabilities

- `silver-notebook-exit-evidence`: Explicit bounded successful-return evidence
  for newly generated load and independent-validation notebooks.

### Modified Capabilities

None. Existing worker effects, input contracts and legacy API behavior stay
unchanged; the prior bounded Bronze-to-Silver change is not rewritten.

## Impact

Only the Bronze-to-Silver generator, its existing relevant compiler tests, the
bounded Silver guide and this new OpenSpec change. New compiled releases have
new notebook/payload hashes. No dependencies, package exports, legacy worker,
existing private artifacts, grants, controllers or live cloud/data effects.
Human source review and separately scoped private/live integration remain gates.
Source semantics/classification and original SQL fidelity are not proved.
