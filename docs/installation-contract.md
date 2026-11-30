# Declared installation human roles (partial substep)

This standard-library-only module implements the **human-role assignment and
declared separation-of-duties substep** of umbrella task 2.1. It is not a complete
installation contract, installer, authenticated role registry or live readiness
check. Existing installation, authorization and execution APIs are unchanged.
Nothing here approves work, issues authority, creates IAM membership, reads
GitHub/Azure/Fabric, or enables execution.

The human accepted this bounded software through
[PR #27](https://github.com/Remc0000/Fabric-Delivery-OS/pull/27), squash commit
`f8ed086c6b9a9ffd60bbdb5c0d0be538ad6d2c4c`. This is not full installation or
live identity acceptance.

## API and explicit schema 1

Import from `fabric_delivery_core.installation_contract` or the integrated
top-level `fabric_delivery_core` package. Public source exports:

- `HUMAN_ROLES`: the seven exact identifiers below.
- `DeclaredHuman(kind, github_user_id)` and
  `HumanRoleAssignment(role_id, human)`.
- `RoleSeparation(first_role, second_role)`.
- `InstallationRolePolicy(installation_id, version, profile,
  required_separations, schema_version)`.
- `InstallationContract(installation_id, policy, assignments, schema_version)`.
- `validate_installation_contract(contract)` returns `InstallationRoleReport`,
  or raises `InstallationContractDenied` with a closed private-value-free reason.

All declaration dataclasses are frozen with immutable nested tuples. Every
constructor field is mandatory; JSON has no defaults. Both versioned records
require the integer `schema_version: 1` (not `true`). `from_json` rejects duplicate,
unknown or missing fields at every nesting level, wrong shapes and nonfinite
JSON constants. Inputs/serialized declarations are bounded to 64 KiB UTF-8.
`to_json` uses sorted object keys, compact separators and ASCII escaping, like
the existing core; `digest` binds those complete declared bytes. Array order
remains significant; pair orientation does not change enforcement semantics.
JSON and digests are private declaration material, not credential/evidence proof.

The exact roles are:

1. `specification_build_approver`
2. `implementation_reviewer`
3. `development_deployment_approver`
4. `test_deployment_approver`
5. `acceptant`
6. `production_deployment_approver`
7. `installation_administrator`

There must be exactly one assignment for each role. Unknown/duplicate roles and
missing assignments are denied. Installation identifiers must be explicit,
nonempty trimmed strings and match the embedded policy. Policy versions are
explicit nonempty trimmed declarations, not authenticated revisions.

`DeclaredHuman` accepts only literal `kind: "human"` and a positive signed-64-bit
integer GitHub user reference. Booleans, numeric strings, floats, zero and negative
IDs are rejected. Agent, service-account, bot and GitHub App kinds are rejected.
**The supplied kind is only an assertion.** A caller can falsely label an App or
agent as human; this validator does not discover that fact or authenticate
credentials. Native human credential provenance remains externally required.

## Configurable separation, not guessed all-unique rules

- `solo` requires an explicitly empty `required_separations` tuple/JSON array.
  It permits a single declared human to hold every role. Multiple humans are
  also permitted; no distinctness requirement is invented.
- `separated` requires at least one explicitly supplied pair. Only listed pairs
  require different GitHub user IDs. All other role sharing remains allowed.
- Self-pairs, unknown roles, duplicate pairs (including reversed duplicates),
  and contradictory solo/nonempty or separated/empty policies are denied.
- Structural parsing is not separation validation. Call
  `validate_installation_contract` to recheck structure and evaluate every pair.
  Any conflict raises `installation_separation_conflict`, with no valid report.

Synthetic, inert example:

```python
from fabric_delivery_core.installation_contract import (
    HUMAN_ROLES, DeclaredHuman, HumanRoleAssignment, InstallationContract,
    InstallationRolePolicy, validate_installation_contract,
)

policy = InstallationRolePolicy("synthetic", "v1", "solo", (), 1)
declaration = InstallationContract(
    "synthetic", policy,
    tuple(HumanRoleAssignment(role, DeclaredHuman("human", 101))
          for role in HUMAN_ROLES),
    1,
)
report = validate_installation_contract(
    InstallationContract.from_json(declaration.to_json())
)
assert report.execution_enabled is False
assert report.authentication == "unknown"
```

A successful report always serializes `scope: "offline_only"`,
`status: "declared_valid"`, `execution_enabled: false`,
`authentication: "unknown"` and `live_execution: "unsupported"`.
It exposes a declaration digest, not user IDs or private installation names.
Constructing/possessing a report is not evidence that validation ran. Neither
success nor declaration JSON is an ApprovalBinding, grant, current effective
policy, separate recorded human decision or safe initiating/self-review proof.
No CLI, loader, local ledger write, policy registration or remote effects exist.

## Bounded checks

Run from the repository with the existing interpreter (no SDK/cloud calls):

```powershell
$env:TEMP = 'D:\Fabric-Delivery-OS\.build'
$env:TMP = $env:TEMP
$env:PYTHONPATH = 'src;tests'
& .build\runtime-venv\Scripts\python.exe -B -m unittest test_installation_contract
openspec validate build-installation-human-roles --strict --no-interactive
```

These tests establish only declared record consistency, strict parsing,
immutability and configurable separation. Full umbrella task 2.1, authenticated
humans, trusted policy administration, per-operation gates and live installation
remain incomplete.
