## Context and scope

Build an own private Azure host using the existing direct-model Foundry SDK
runtime on Windows with existing Python >=3.11. Support only a trusted single
host and ordinary durable local disk. Not Foundry Hosted Agent, Fabric Apps,
ephemeral containers, network-share SQLite or a distributed coordinator.

The external trusted broker must already prepare genuine authorized READY work
through supported private registry, authorization, spend and version-2 outbox
ledgers. Scripts do not create these ledgers, requests, human decisions, grants,
prices, policies, reservations, identities or queue entries.

## CLI and configuration boundary

Keep `fabric-delivery` unchanged. The new installed `fabric-delivery-agent`
supports `preflight --config FILE` (exit 3: local pass/live blocked; exit 2:
failure), `framework-digest` (public installed code digest) and only explicit
`run-one --config FILE --request OPAQUE_REF`. No polling, retry, adoption,
credential fallback or daemon. START defaults to preflight and rejects a request
in that mode. It invokes the installed executable by exact path with argument
arrays, never an evaluated command string.

`AgentHostConfig` requires exactly schema-1 fields: `schema_version`,
`installation_id`, `solution_id`, `registry_path`, `authorization_path`,
`spend_path`, `outbox_path`, `input_directory`, `output_directory`, `runtime`.
The nested object is the exact existing `AgentRuntimeConfig` JSON contract.
Distinct protected durable ledger files remain external prerequisites.
Builder confirms `fabric_delivery_core.host_operator.main(argv=None)` and
`preflight_host` returning `HostPreflightReport` with `.checks`,
`.offline_checks_passed`, `.exit_code`, `.to_json()`. Its sanitized preflight
report uses the existing OfflineReport shape with config/sdk/files/framework
snapshot checks. The scripts depend only on console behavior and exit codes.

Public `agent_host` names are `AgentHostConfig`, `AgentHostDenied`,
`AgentHostResult`, `framework_snapshot_digest`, `run_private_analysis_once`.
Public `host_operator` names are `HostPreflightReport`, `preflight_host`, `main`.
Success JSON is exactly schema_version/status/untrusted_proposal/
requires_human_approval with values 1/succeeded/true/true. Denial JSON is exactly
schema_version/status/reason with values 1/denied/closed reason. Preflight has
exactly schema_version/scope/offline_checks_passed/execution_enabled/
live_execution/live_blockers/checks; fixed values 1/offline_only/false for
execution-enabled/unsupported for live-execution. Check entries have exactly
name/status/reason; names config/sdk/files/framework_snapshot. Only the separate
public framework-digest command emits a digest; no private IDs/usage are emitted.

## Bindings and irreversible outcomes

`manifest.framework_digest` must equal `framework_snapshot_digest()` over all
actual sorted package `*.py` bytes, not a repository/version label or selected
file subset. `profile.worker_digest` binds the existing runtime worker/config.
The only prompt is protected
`input_directory/prompt-<64-lowercase-hex>.txt`, with exact UTF-8 byte digest.
Strip the `sha256:` prefix only for the Windows filename; keep the full digest
in all ledger bindings. Main explicitly approved this correction on 2026-11-29.
Strip only a validated canonical prefix for the fixed basename; never use a
colon-bearing/ADS filename, alternative path or silent fallback.
No caller-selected prompt path or runtime code is accepted.

The host claims only already READY private records, persists the existing
exclusive one-shot intent, and emits immutable private proposal/receipt records.
Model text is UNTRUSTED and requires subsequent human approval, never executable
instructions or a source of grants. Complete actual usage settles using the
bound price; unknown/malformed/late/cancelled or uncertain usage retains the
existing reservation and burned claim. No retries, adoption, refunds or assumed
zero usage. Local deadlines are not server cancellation or cloud invoice proof.

Builder reports a host-local `_BoundDispatchStore` subclass reusing native
claim/finish/receipt/mark-unknown operations, with readonly registry/policy and
grant/reservation/price/budget guards inside the inherited finish transaction.
This is reported design, not independent correctness evidence; no legacy-store
SQL write or schema modification is proposed. Tests must establish completion
guards and unknown reserve retention under drift before acceptance.

## Installer decisions

1. Require explicit existing Python executable, framework wheel, expected SHA256,
   approved SDK wheelhouse and a NEW private destination. Reject root, UNC,
   relative, non-fixed-drive, reparse ancestor and existing destination paths.
2. Hash the framework wheel before filesystem effects or running Python.
   A matching hash is integrity only: approved feed provenance and review of
   every executable wheel/Python source remain manual trust prerequisites.
3. Run existing Python in isolated/no-bytecode mode to check >=3.11. Exclusively
   create a new destination, place temp/cache underneath it and create a venv.
4. Install an explicitly enumerated flat, approved local wheelhouse with
   `pip --no-index --no-deps`, then the framework wheel with the same flags.
   This avoids dependency resolution and remote direct-reference downloads.
   `pip check`, framework version metadata and all five exact SDK pins verify
   dependency completion; there is no online repair.
5. Clear inherited PIP settings only in this process, use `PIP_CONFIG_FILE=NUL`,
   disable user site/cache/version checks, restore the process environment.
   Do not change machine/user settings, repository source/configuration or TLS
   settings. A separately authorized fresh synthetic `.build` destination is
   permitted; Git ancestry alone is not an installation-path hazard.
6. Verify the installed console executable and public digest. Installation
   success means local packaging checks only, not config/ACL/identity readiness.
   Failure after destination creation preserves partial state; report incomplete,
   reconcile privately and choose a new path. Never delete/reset/adopt.

ACL checks and path syntax are not IAM proof; malicious same-user races are
outside the trusted-host boundary. Operators must prevent concurrent mutation
of wheels, executables, path ancestors and private state. INSTALL never starts
a worker or creates configuration/ledger/cloud/service state.

## Output and recovery

Wrappers suppress child stdout/stderr except a validated public digest; messages
are fixed concise status codes, with no config/path/input/exception dumps.
START relays recognized CLI exit codes, not private model text. Private receipt
review is a manual authorized operation. Wrapper/host failure is not evidence
that the claim is reusable or the provider did not charge.

Updates use a fresh destination, new provenance review/digest/worker binding and
separate broker authorization for new work. No migration/adoption of burned
claims or immutable receipts. Uninstall is manual software retirement after
reconciliation; preserve ledgers, attempts and receipts according to private
retention rules. No automated uninstall or service activation.

## Verification plan

Static PowerShell AST, JSON shape, strict OpenSpec and owned-file whitespace
checks passed on 2026-11-29 (see tasks). Main supplied source and clean-installed
full suites of 397 passes each, zero skips; installed verification ran outside
checkout with actual SDK/mock model and all 24 package Python files byte-matched.
Independent tests confirm 50 new host/CLI cases. First clean installation
default preflight exits 3; missing-request RunOne exits 2 with four synthetic
databases unchanged/no outputs. A second distinct fresh offline installation
and four-file fixture passed installer 0/preflight 3 with the same framework
digest. Both installations used only 33 approved local binary wheels. Synthetic
broker records/mock providers cannot prove human/input/source classification,
ACL, MI, supply chain, cancellation or cloud invoice authenticity.

## Remaining gates

Human review; every external broker/native-human approval, private input/
classification/ACL, identity/network/model/budget/cloud setup and paid execution
gate remains pending. Broader negative installer coverage and explicit SDK
source/signature inspection not separately supplied are not inferred from test
totals. Local source/mock/installed/second-install evidence is recorded in tasks;
none constitutes full platform or live acceptance.
