# Private Azure agent host — bounded operator assets

**Not a deployed host, authority bootstrap or complete released platform.**
This software slice adds reusable INSTALL/START assets for an adopter-owned
private Windows host with Foundry direct-model SDKs. Following main's subsequent
explicit authorization, this worker completed one targeted fresh D: synthetic
offline installation smoke. Main subsequently supplied complete source and
installed-wheel local suites plus first/second installation preflight evidence.
No live model call was executed. The human accepted this bounded software through
[PR #25](https://github.com/Remc0000/Fabric-Delivery-OS/pull/25), squash commit
`bad78576dbcf09da15e467bee18341cd8fe61f5f`. All live gates and broader negative-case
coverage not specifically evidenced remain pending.

Not Foundry Hosted Agent or Fabric Apps. Existing Python **>=3.11** and
PowerShell on Windows are required. Support is limited to one trusted host with
ordinary private durable local fixed-drive files and DELETE-journal SQLite.
Ephemeral/container storage, UNC/network shares, reparse paths, distributed
ledgers and automatic service/scheduler hosting are unsupported.

### Python and wheel compatibility

The Python version floor is an interface requirement, not security-patch approval.
Select a maintained patched interpreter from an approved source and review its
provenance. Every native wheel must match its actual architecture and ABI; never
reuse CPython 3.13 native packages or site-packages with CPython 3.14.

A separate CPython 3.14.10 embeddable test stage verified 33 exact installed SDK
pins, real imports/constructor compatibility and ten synthetic Foundry adapter
tests. External-network/process counters were zero; asyncio's Windows loopback
socketpair was allowed. That harness is not a security sandbox. Its original
inline source was not retained; detailed results remain private.
This does not prove INSTALL with an ordinary 3.14 venv, live authentication or a
deployed host. The embeddable test stage is not a supported substitute for the
ordinary Python/venv installation required below.

A subsequent [ordinary patched-runtime proof](ordinary-runtime-installation-proof.md)
used the authentic PSF standard CPython 3.14.10 AMD64 ZIP, not the embeddable
stage, and the unchanged INSTALL with compatible approved wheels. The exact
`0e04dd3` candidate passed all 567 installed cases/39 modules and actual default
START returned exit 3/live-blocked with unchanged empty synthetic stores.
This closes only the demonstrated local ordinary-venv/software compatibility
gap; private Azure hosting, native authority and live acceptance remain open.
The [private offline kit](offline-patched-host-kit.md) subsequently packaged
these verified inputs with only relative inventory names. A fresh kit-only
installation matched the prior tested bytes/versions; no public release,
second-adopter acceptance or actual host activation is claimed.

### Accepted aggregate package evidence

The human-accepted PR #27 revision
`f8ed086c6b9a9ffd60bbdb5c0d0be538ad6d2c4c` was separately built with standard
setuptools into a new framework wheel. All 27 packaged Python files matched its
frozen checkout, including the nine declared-role exports and both console
entrypoints. A fresh offline CPython 3.13 installation passed seven role-contract
and five broker-isolation cases outside checkout, with installed module paths
asserted. The installer and 33 approved CP313 dependency wheels were unchanged.
All new installation/cache/test files stayed on D:; the existing venv launcher
used its already installed base interpreter on C:.

The private artifact is not a published release or a complete installer.
Adopters supply their own reviewed wheel/hash and ABI-compatible approved
dependencies. This proof does not establish a patched live interpreter,
CP314 venv installation, authentication, hosting or native execution authority.

### Pending-review optional package evidence

A separate wheel from unaccepted commit
`26acddcf4ad9a96b3120aacbc1bbfc0d3911a5a9` contains all 33 Python files across
core, external approval verification and control run linkage. Its SHA-256 is
`b93ffaf71ffbda1513a06b1aab02d7a8132c2af78349ca2b8c9a9699e55b2294`.
All 38 RECORD entries and frozen/installed file hashes were checked. Eight
focused installed cryptographic, isolation and run-link cases passed without
skips in a retained parent harness, separately from the original agent's
conversation-only 37-case report. Local dependency-import loopback probing is
not an external connection or security-sandbox proof.

The existing framework-digest helper covers only core files; the wheel hash
and separate all-package file map bind the optional packages. This private
CP313 artifact preserves the accepted PR #27 package rather than replacing it.
It is not human acceptance, an ordinary patched host installation, an issuer
or a live deployment.

The separately frozen consent-state revision
`79636de9e572e6bbe37697387c6b2e4ba16f8ecd` was also packaged without replacing
earlier artifacts. All 35 Python files across four packages and 40 RECORD
entries matched, and 17 focused installed cases passed with zero skips in a
retained harness. Wheel SHA-256:
`4010588a263c303a61a2b4ce5cbe5ebd69ebe68dfc1bc60676f55b5a9fc12b87`.
This remains offline CP313 evidence; consent state neither authenticates
ingress nor supplies fresh scope consumption, an issuer or live authority.

## What is reusable

- [INSTALL](../scripts/install-private-agent-host.ps1): new isolated venv from
  trusted, explicitly supplied local wheels; never starts a worker.
- [START](../scripts/start-private-agent-host.ps1): defaults to read-only
  preflight; only explicit `RunOne` can invoke one privileged attempt.
- [Synthetic config](../examples/private-agent-host.synthetic.json):
  **SYNTHETIC / NOT AUTHORITY**, not a usable installation or identity.
- [Specification and evidence checklist](../openspec/changes/build-private-azure-agent-host/tasks.md).

The separate installed `fabric-delivery-agent` entrypoint preserves the existing
`fabric-delivery` offline CLI. Builder confirms:

| Command | Scope and exit |
| --- | --- |
| `framework-digest` | Read-only public JSON `{schema_version: 1, framework_digest: "sha256:<hex>"}`; exit 0 |
| `preflight --config FILE` | Local read-only checks only; 3 local-pass/live-blocked, 2 failure |
| `run-one --config FILE --request OPAQUE_REF` | Existing authorized READY work only; 0 confirmed completion, otherwise 2 closed failure |

START intentionally suppresses child stdout/stderr; only fixed redacted status
messages are returned, never model text, private config or exceptions. A success
is not approval of the UNTRUSTED proposal. Inspect private immutable receipts
only through a separately authorized private operator workflow.

### Frozen public Python API and JSON fields

Builder confirms public names:

- `fabric_delivery_core.agent_host`: `AgentHostConfig`, `AgentHostDenied`,
  `AgentHostResult`, `framework_snapshot_digest`, `run_private_analysis_once`.
- `fabric_delivery_core.host_operator`: `HostPreflightReport`, `preflight_host`,
  `main`.

CLI success JSON is exactly
`{"schema_version":1,"status":"succeeded","untrusted_proposal":true,"requires_human_approval":true}`.
Closed failure JSON is exactly
`{"schema_version":1,"status":"denied","reason":"<closed reason>"}`.
Neither includes private paths, request/execution IDs, model text or usage.
The only CLI digest emitted is the PUBLIC framework digest.

Preflight JSON has exactly `schema_version`, `scope`, `offline_checks_passed`,
`execution_enabled`, `live_execution`, `live_blockers`, `checks`.
Fixed values are `1`, `offline_only`, `false` for execution-enabled and
`unsupported` for live-execution. Each check has exactly `name`, `status`,
`reason`; check names are `config`, `sdk`, `files`, `framework_snapshot`.
`HostPreflightReport` exposes `checks`, `offline_checks_passed`, `exit_code`,
`to_json()`. Root exports/packaging are main-owned.

## Mandatory manual prerequisites

Before any real installation/execution, the authorized operator must:

1. Obtain existing Python and **all** framework/SDK/transitive dependency wheels
   from its own approved feed. Review provenance, signatures/attestations as
   applicable, actual source and versions outside Python. Supply a separately
   trusted framework SHA256. **Hash equality is integrity, not provenance/trust.**
   The script does not fetch packages or establish SDK supply-chain authenticity.
2. Approve/provision its own private Azure host, ordinary durable disk, host
   hardening, backup/retention and private ACLs on code, config, input, output and
   distinct ledgers. Prevent same-user/concurrent path or wheel mutation.
   Path validation and Python file modes do not prove ACL/IAM/storage integrity.
3. Separately approve/configure Foundry/Azure OpenAI model deployment, exact
   supported API version, private DNS/network access and explicit managed
   identity tenant/client/object context with least-privilege rights. No keys,
   human Azure CLI fallback or credentials are created/accepted by scripts.
   Keep secrets external (approved identity/Key Vault/environment policy), not
   in public files or command-line arguments. No new roles are granted here.
4. Authenticate native human review and exact request/scope externally. A trusted
   broker must already prepare genuine authorized READY records using supported
   registry/authorization/spend/version-2 outbox ledgers. The worker does not
   accept JSON grants or create requests, grants, policy, prices, reservations,
   budgets, approvals or queue entries. Configuration has no `trust=true` flag.
5. Classify and approve actual inputs/source access; protect exact immutable
   prompt bytes and independently verify source/native-human authenticity.
   Synthetic metadata and local digests do not authenticate those facts.
6. Establish bound prices, existing reservations, approved budgets, cloud cost
   monitoring and explicit reconciliation ownership. Complete actual usage is
   required; local reservation bounds and cancellation are not invoice caps or
   proof of provider cancellation. Unknowns retain reserves and burned claims.
7. Review the installed framework digest and runtime/config worker binding,
   freeze broker manifests/profiles accordingly, obtain human implementation
   review, and separately authorize any actual paid one-shot use.

No script creates any of these prerequisites. Do not use private-pilot
configuration or public logs for private state. No Fabric/GitHub/source access,
VM/cloud creation, model call or service activation is part of installation.

## Installation — instructions for later authorized operators

**Execution requires explicit separate authorization.** Inputs are parameters,
not real installation values. Choose a NEW destination with an existing private
parent, preferably outside repositories. Main explicitly authorized fresh
synthetic installation artifacts in this repository's D: `.build` directory;
the installer does not reject that location merely because a Git ancestor exists.
Effects remain confined to the NEW destination, without editing repository
source/configuration or existing installations. Real adopter installation
directories must remain private and excluded from source control.

```powershell
# Values below must be supplied by the separately authorized operator.
& .\scripts\install-private-agent-host.ps1 `
    -PythonExecutable $ExistingPythonExe `
    -WheelPath $ReviewedFrameworkWheel `
    -ExpectedSha256 $SeparatelyTrustedWheelSha256 `
    -SdkWheelhousePath $ApprovedLocalWheelhouse `
    -Destination $NewPrivateSoftwareDirectory
```

The SDK wheelhouse must be **flat**, containing only the explicitly approved
`.whl` files (1–200), including every needed transitive dependency. No sdists,
directories, online resolution or implicit additions. Conflicting wheels or
missing dependencies fail closed; obtain/review corrections externally.

INSTALL checks local paths/reparse ancestors/non-root/non-existing destination,
framework hash before effects and Python >=3.11. It creates `venv`, `temp` and
`pip-cache` under the destination; uses `PIP_CONFIG_FILE=NUL`, clears inherited
PIP overrides only in its process and restores environment settings afterward.
No index, public PyPI, Gallery, automatic downloads, Install-Module, updates,
TLS bypass or repository source/configuration edits. All wheel installs use `--no-index --no-deps`;
SDK wheels are enumerated explicitly, so a dependency's URL cannot trigger
resolver downloads. `pip check` proves installed dependency consistency only,
not trusted origins or optional expert capabilities.

Completion verifies the framework wheel's version metadata, the console
entrypoint and these exact SDK metadata pins:

| Distribution | Version |
| --- | --- |
| agent-framework-core | 1.26.0 |
| agent-framework-openai | 1.18.2 |
| azure-identity | 1.25.3 |
| openai | 3.57.0 |
| httpx2 | 2.16.2 |

It prints `INSTALL_LOCAL_COMPLETE_NOT_AUTHORITY` and the validated public
framework digest, then exits 0. `.installation-incomplete` is retained as
create-only historical evidence; `.installation-complete` is created only at
successful completion. Neither marker authenticates a host or grants permission.

**Failure:** exit 2; either `INSTALL_REFUSED_NO_INSTALLATION_CREATED` or
`INSTALL_INCOMPLETE_RECONCILE_PRIVATELY_USE_NEW_PATH`. Partial installations,
temp/cache and markers remain untouched. Do not delete/reset/re-run into that
destination or adopt it. Reconcile privately, obtain new reviewed artifacts if
needed and choose a new destination. The script never repairs online or rolls back.

## Private config and immutable input

Copy/review the synthetic example only in separately authorized synthetic tests.
For real use, the operator supplies a private exact schema-1 JSON object:
`schema_version`, `installation_id`, `solution_id`, `registry_path`,
`authorization_path`, `spend_path`, `outbox_path`, `input_directory`,
`output_directory`, `runtime`. Duplicate/missing/extra keys are refused by core.
The nested `runtime` is the exact existing
[AgentRuntimeConfig](bounded-agent-runtime.md#strict-version-1-private-configuration).
Example UUIDs, hostname, API version and paths are deliberately invented;
syntactic validity does not mean provider support, identity validity or authority.
No real ledger/config is created by INSTALL.

`manifest.framework_digest` binds **all actual sorted installed package `.py`
files** through `framework_snapshot_digest()`, including host/operator, not a
version label or checkout snapshot. `profile.worker_digest` separately binds
the existing runtime worker/config. Code updates therefore invalidate prior
bindings; broker approval must not silently refresh them.

The prompt is a fixed digest-named file under protected `input_directory`, not
a caller-selected path: `prompt-<64-lowercase-hex>.txt`. Main explicitly approved
this Windows correction on 2026-11-29: strip only the validated `sha256:` prefix
for the fixed basename, retaining full canonical immutable ledger digests.
No literal colon/ADS, alternative path or silent fallback is permitted.
The content must match the manifest input digest over exact UTF-8 bytes, without
BOM/newline/encoding normalization or substituted instructions.

Builder reports immutable outputs under private `output_directory`:
`host-<execution_id>.intent.json`, `.proposal.json` and `.receipt.json`.
The proposal is UNTRUSTED, requires human approval and grants no authority;
receipt anchors the digest and committed job. Builder confirms
`fabric_delivery_core.host_operator.main(argv=None)` and `preflight_host`
returning `HostPreflightReport` (`checks`, `offline_checks_passed`, `exit_code`,
`to_json()`). Preflight uses sanitized OfflineReport-shaped config/sdk/files/
framework-snapshot checks. Wrappers depend only on CLI.

Closed core reasons include `host_config_invalid`, `host_files_unsupported`,
`host_storage_failed`, `host_request_denied`, `host_not_ready`,
`host_binding_changed`, `host_framework_changed`, `host_input_changed`,
`host_bounds_mismatch`, `host_cancelled`, `host_runtime_denied`,
`host_usage_unknown`, `host_output_invalid`, `host_replay`,
`host_outcome_unknown`, `host_completion_ambiguous`. START does not print private
diagnostics or reinterpret a closed reason as retry permission.

## Preflight, then separately authorized one-shot

```powershell
# DEFAULT: never dispatches, writes model state or authenticates MI.
& .\scripts\start-private-agent-host.ps1 `
    -InstallationPath $InstalledPrivateSoftwareDirectory `
    -ConfigPath $ExplicitPrivateConfig
```

Exit **3** / `PREFLIGHT_LOCAL_PASS_LIVE_BLOCKED` is expected when local checks
pass. It is not runtime authorization or live readiness. Exit 2 is failure.
Preflight does not create ledgers/model clients/identities or prove native human,
input/source classification, ACL, MI, SDK provenance, cancellation or invoices.
Main owns root README/packaging integration; assets require the separate installed
`fabric-delivery-agent.exe`, not the earlier runtime-only wheel.

```powershell
# Only AFTER separate trusted-broker/live authorization. Never a startup loop.
& .\scripts\start-private-agent-host.ps1 `
    -InstallationPath $InstalledPrivateSoftwareDirectory `
    -ConfigPath $ExplicitPrivateConfig `
    -Mode RunOne `
    -Request $ExistingOpaqueReadyRequestReference
```

Only one invocation is made. Request references must begin alphanumeric and
contain only alphanumerics, `.`, `_`, `:`, `-` (maximum 256 characters);
references are private opaque identifiers, not commands/prompts/grant JSON.
A request in Preflight mode is refused. Root/UNC/reparse/missing executable/config
paths or a missing completion marker fail closed. No human CLI/API-key fallback,
shell evaluation, tools/MCP/skills loading, retry, loop or scheduler.

Exit 0 means confirmed completion with private receipt requiring human review.
Any failure/unknown outcome means **stop and reconcile privately**, not retry.
Unknown usage retains existing reservation and burned claim. Never overwrite,
adopt, refund or infer that cancellation prevented provider charging.

## Smoke and acceptance evidence

Main authorized one targeted installer smoke by this asset worker. It initially
refused without creating the destination because an unnecessary Git-ancestor
guard rejected the explicitly approved fresh `.build` location. Removing that
guard allowed the exact authorized inputs to complete with exit 0, including
the original inherited PYTHONPATH/TEMP/TMP settings. The new destination contains
both historical incomplete and successful completion markers; nothing was
deleted or adopted. No START/preflight/fixture/model call was made.

### Main-supplied final local evidence

- **397 source tests pass, zero skips.**
- **397 clean-installed wheel tests pass, zero skips**, outside checkout using
  tests-only PYTHONPATH, the actual SDK and mocked model.
- All **24** installed package Python files match source bytes; fresh import
  loads no SDK/Spark libraries.
- Independent test owner confirms **41 host + 9 CLI = 50** new stable tests,
  included in the full suite, not additional to its 397 cases.
- First clean installation: default START preflight **3**; explicit RunOne
  synthetic missing request **2**; four synthetic database files unchanged
  byte-for-byte and no outputs.
- **Second distinct fresh offline installation**, new four-file synthetic
  fixture and distinct synthetic installation ID: installer **0**, default
  preflight **3**, same installed framework digest:
  `sha256:cb1b616f4f75ca53a7beabaffb8e37f4ab42c249e7a1975b4ece4a51a064893b`.
- Both installations use only the same **33 approved local binary wheels**.
  No grants, credentials or services were created by the smoke; no real
  model/cloud call was made.

This worker records supplied evidence without rerunning suites, installs or
START. Human review is accepted through PR #25; **all live gates remain unchecked**. Aggregate results
do not independently establish every negative installer case (wrong hash/old
Python/incomplete wheels/root/UNC/reparse/existing paths) or new SDK signature
inspection; the checklist distinguishes supplied proof from remaining coverage.

Sanitized evidence belongs in the change checklist; private paths/state/receipts
stay private. Successful synthetic tests prove software behavior only, not a
complete platform, authenticated broker, live MI or paid-model safety.

Main reports preparing a lock of all 33 exact currently installed SDK/dependency
versions and their binary wheels via the already user-approved protected feed,
with `--no-deps`, no fallback/new versions or installed-environment changes.
That feed preparation is separate from the installed/synthetic proof above;
neither establishes live SDK supply-chain or identity authenticity.

## Updates, retirement and uninstall

Updates require new reviewed wheels/hash and a NEW destination, repeating
offline completion and preflight. Review the new installed framework digest and
worker/config binding; the broker separately prepares new authorized work.
Never reuse old claims, refresh immutable grants or migrate/adopt partial runs.
There is no automatic upgrade, service start or ledger migration.

Uninstall is a separately authorized manual retirement: establish that no worker
is active, reconcile all reservations/claims/unknowns, preserve immutable attempts,
receipts and ledgers under retention/backup policy, then remove only the reviewed
software destination through the operator's controlled process. This guide
does not authorize deletion, revoke roles or cancel cloud billing. Scripts have
no uninstall/delete, process-kill-by-name or service/scheduler operations.
