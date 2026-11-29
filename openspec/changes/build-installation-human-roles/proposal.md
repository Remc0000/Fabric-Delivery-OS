## Why

The selected 2026-11-29 independent software continuation needs usable typed
human-role assignments and configurable separation checks, not another whole
installation plan. Existing umbrella human-authorization requirements distinguish
seven human roles and allow explicitly configured solo operation.

## What Changes

- Add strict immutable schema-1 declared role policy and complete assignments.
- Validate only explicitly configured different-human role pairs, returning an
  inert offline declaration report or a closed denial.
- Add synthetic behavioral tests and direct-import API documentation.
- Keep supplied human kind an assertion, authentication unknown and execution
  disabled. No approvals, grants, IAM, OAuth, remote identity proof or bootstrap
  implementation follow.

## Capabilities

### New Capabilities

- `installation-human-roles`: Offline declared human-role consistency and
  configurable separation-of-duties validation.

### Modified Capabilities

None. This is a partial substep of umbrella task 2.1, not completion of installation
or the existing full human-authorization capability.

## Impact

One new standard-library core module, one focused unittest module, one guide and
this OpenSpec change. No existing code/schema/CLI changes, dependencies, live calls
or installation-state effects. Parent integration owns any package-level exports.
