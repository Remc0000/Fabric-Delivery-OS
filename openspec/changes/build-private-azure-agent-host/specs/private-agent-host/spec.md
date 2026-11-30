## ADDED Requirements

### Requirement: Separate bounded private host interface
The host SHALL retain the existing offline CLI and legacy stores unchanged and
SHALL expose a separate `fabric-delivery-agent` console entrypoint. Preflight
SHALL be read-only, create no model/client/identity or state and return 3 for
local-pass/live-blocked or 2 for failure. `framework-digest` SHALL report the
public installed framework code digest. Execution SHALL require explicit
`run-one --config FILE --request OPAQUE_REF`.

#### Scenario: Operator omits an execution mode
- **WHEN** START receives an installed destination and explicit configuration
  but no mode
- **THEN** it invokes only preflight and cannot dispatch a worker.

#### Scenario: Local checks pass
- **WHEN** the strict local configuration and required installed code/SDK
  checks pass
- **THEN** preflight exits 3 without granting live authority or modifying state.

### Requirement: Existing authoritative READY work only
The privileged host SHALL act only on genuine already READY records prepared
by an external trusted broker through supported private ledgers. It SHALL NOT
bootstrap requests, approvals, grants, prices, policies, reservations or queues.

#### Scenario: Work lacks existing authorization
- **WHEN** a request is missing, not READY, inconsistent, expired or unbound
- **THEN** execution is refused without manufacturing missing authority or work.

### Requirement: Exact immutable bindings
The host SHALL accept only the exact schema-1 AgentHostConfig and nested existing
AgentRuntimeConfig. It SHALL bind the manifest framework digest to all actual
sorted installed package Python files and the profile worker digest to existing
runtime worker/config bytes. It SHALL read only the protected digest-named prompt
and validate its exact UTF-8 bytes. The Windows prompt filename SHALL be
`prompt-<64-lowercase-hex>.txt`, stripping `sha256:` only for the filename,
never from the immutable ledger digest. It SHALL validate the canonical prefix
before deriving that fixed basename and SHALL NOT use literal colon/ADS names,
alternative paths or silent fallback.

#### Scenario: Installed framework or prompt drifts
- **WHEN** actual package bytes, runtime/config or protected prompt do not match
  the existing immutable bindings
- **THEN** it refuses execution without refreshing, adopting or weakening them.

### Requirement: Immutable untrusted proposal and complete usage
The host SHALL produce only immutable private proposal/receipt records and
SHALL label model text UNTRUSTED requiring later human approval. Settlement
SHALL use complete actual provider usage and the bound price. Unknown outcomes
SHALL retain the existing reservation and burned claim without retries, adoption,
refunds or assumed zero usage.

#### Scenario: Usage is uncertain after dispatch
- **WHEN** output or usage is missing, malformed, late, cancelled or uncertain
- **THEN** no success or refund is asserted and the reservation/claim remain held.

### Requirement: Offline create-only installer
INSTALL SHALL require existing Python >=3.11, an explicit local framework wheel
and expected SHA256, an approved local SDK wheelhouse and NEW private fixed-drive
destination. It SHALL refuse roots, UNC, reparse paths and existing destinations,
verify the wheel hash before effects, create an isolated venv and install only
enumerated local wheels with no index/dependency resolution. It SHALL verify
dependency completion and exact SDK pins. Temp/cache SHALL reside under the
selected destination, PIP settings SHALL be process-local and errors redacted.

#### Scenario: Hash differs or destination exists
- **WHEN** the expected wheel hash differs or the destination already exists
- **THEN** installation fails before creating or adopting an installation.

#### Scenario: Offline installation fails after creation
- **WHEN** venv, package or completion verification fails
- **THEN** partial state is preserved and incomplete/reconcile/new-path guidance
  is returned without deletion, reset, download or online repair.

#### Scenario: Operator supplies a standard patched Windows runtime ZIP
- **WHEN** an operator separately verifies an authentic maintained publisher
  standard runtime archive, extracts it without manager/registry changes and
  supplies its ordinary venv-capable executable with ABI-compatible approved wheels
- **THEN** INSTALL uses its existing create-only local-wheel contract, not an
  edited embeddable runtime, CP313 native reuse in CP314 or a live-host trust claim.

### Requirement: Explicit start and external authenticity gates
START SHALL validate local installed executables/config paths and safe arguments,
default to preflight, and permit only explicit one-shot mode and opaque request.
Scripts SHALL NOT activate services/schedulers, use human Azure CLI/API-key
fallback, loop, retry, create identity/ledger/config/cloud resources or claim
native-human/input/source classification/ACL/MI/cancellation/invoice authenticity.

#### Scenario: Caller requests looping or supplies a prompt
- **WHEN** unsupported options, arbitrary commands or prompt overrides are given
- **THEN** no worker is launched.

### Requirement: Evidence is not platform acceptance
Documentation SHALL distinguish static, synthetic, installed, SDK, source,
human and live proof. A second distinct fresh synthetic installation SHALL be
an acceptance criterion, not an inferred success. All manual trusted-broker,
ACL, identity, input, budget, approval and cloud prerequisites SHALL be explicit.

#### Scenario: Synthetic checks pass
- **WHEN** main supplies actual fresh-install and synthetic test evidence
- **THEN** only that evidence is recorded and remaining human/live gates stay open.

#### Scenario: A private offline kit relocates verified software inputs
- **WHEN** the verified ordinary runtime archive, exact wheel, ABI-compatible
  approved wheels and unchanged scripts are staged with relative names and
  complete inventory hashes into an inert private software kit
- **THEN** no configuration, credential, ledger, source row, private mapping or
  raw log is included, a fresh kit-only byte/metadata installation check remains
  distinct from a repeated suite, and no release/adopter/live authority is inferred.
