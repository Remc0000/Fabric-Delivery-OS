## Purpose

Establish prerequisites and least-privilege installation state explicitly,
without turning a readiness check into permission to alter an environment.

## ADDED Requirements

### Requirement: Preflight reports actual readiness
The system SHALL check applicable CLI versions, skill/tool availability,
authentication, repository features, identities, model access, and Fabric
capabilities. Results SHALL distinguish ready, missing, incompatible,
unauthorized, unknown, and not applicable. Unknown MUST NOT mean permitted.
Checks SHALL follow the explicitly selected profile. GitHub-native v1 SHALL
verify native agent/model/credit availability, applicable licensing and actual
protection/secret/ref boundaries without requiring a Foundry host, endpoint or
quota. Fabric workload identities and connectivity SHALL still be checked where
required. Optional-profile checks SHALL NOT become unrelated release blockers.

#### Scenario: A policy cannot be inspected
- **WHEN** the caller lacks access to a required policy
- **THEN** preflight reports the uncertainty and blocks dependent operations
- **AND** it does not infer permission from a successful login

#### Scenario: An installation uses the GitHub-native profile only
- **WHEN** no Foundry resource or separate Azure model host is configured
- **THEN** those optional checks report not applicable
- **AND** required native credit/protection and Fabric access checks still block if missing or unknown

### Requirement: Offline input checks never assert live authorization
The bounded offline operator SHALL validate strict local frozen manifest input,
current validity, optional private spend-plan binding and conservative arithmetic,
and supported Python dependency imports without credentials, API calls, ledger
writes or worker effects. It SHALL expose only allowlisted diagnostic codes,
without echoing private input identifiers, values, paths or raw exceptions.
Missing or unknown local requirements SHALL NOT be reported as passed.
Full installation readiness and execution authorization remain unsupported.

#### Scenario: All supplied offline inputs are valid
- **WHEN** a current manifest, compatible local spend plan and supported imports pass
- **THEN** preflight reports offline checks passed but live execution unsupported
- **AND** it exits with the live-blocked code rather than a successful deployment signal

#### Scenario: The caller mistakes local bounds for available budget
- **WHEN** a supplied prospective maximum fits its local policy cap
- **THEN** offline checks do not claim ledger headroom, authentic pricing or operation authority
- **AND** no reservation, approval or dispatch occurs

#### Scenario: Invalid arguments or private files contain sensitive values
- **WHEN** offline parsing or validation fails
- **THEN** output contains generic failure codes without the supplied values or paths

### Requirement: A synthetic dispatch exercise is isolated from installations
The operator MAY provide a disposable local dispatch self-test, accepting no
installation files, credentials, worker inputs or approval assertions. It SHALL
use only fresh temporary synthetic state and remove its files. Success SHALL
mean only the inert local cycle passed, with live execution still unsupported.

#### Scenario: An operator runs the inert cycle
- **WHEN** synthetic grant, reservation, queue claim, completion and replay checks pass
- **THEN** local exercise success is reported without private values or live-readiness authority
- **AND** no existing installation ledger, human credential, external worker or API is used

### Requirement: Setup is reusable and its manual boundaries are documented
The framework SHALL prefer reviewed, parameterized scripts for supported setup
operations across adopter-owned projects, with private installation
configuration rather than embedded installation values. Every setup change
SHALL update the related OpenSpec and README instructions, including prerequisites,
automation availability, exact manual UI steps, credential/permission scope,
observable verification, failure/pause behavior and recovery or cleanup.
Scripts SHALL report incomplete, human-action-required, blocked or unknown state
without live-ready success. Proposed automation SHALL NOT be described as shipped.
Resumption SHALL revalidate actual state and SHALL NOT weaken protections,
broaden grants or perform a human approval to complete setup.

#### Scenario: An App registration form ignores URL-prefilled values
- **WHEN** the actual form lacks the intended fields or permissions
- **THEN** the README supplies the exact manual configuration and requires inspection
- **AND** onboarding never treats URL intent as verified App or installation state

#### Scenario: Installation requires a private key
- **WHEN** GitHub requires key generation before installing an App
- **THEN** setup pauses until approved protected key enrollment and redacted synthetic checks are ready
- **AND** keys and tokens never enter chat, Git, command-line literals or public Actions

#### Scenario: GitHub offers OAuth client secrets and App key pairs separately
- **WHEN** an adopter needs an App private-key PEM for protected enrollment
- **THEN** README directs them to Key pairs, not Client secrets, and preserves the actual key download rather than converting a secret string or text file
- **AND** an exposed secret is revoked by its owner without publishing its value or deleting unrelated OAuth credentials

#### Scenario: An owner supplies an installation binding
- **WHEN** onboarding records the installation ID from the installed App's Configure page
- **THEN** it distinguishes that ID from the App ID and excludes credential URLs, OAuth callbacks and query parameters
- **AND** a human report or ordinary CLI repository access is not substituted for authenticated installation and effective-scope evidence

#### Scenario: The optional Azure/public-control profile verifies installation scope
- **WHEN** an adopter selects that profile and confirms its reviewed source/private-registry-bound native verification plan outside the agent
- **THEN** a supported helper authenticates the App/owner/installation and exact selected-only permissions, uses at most one temporary metadata-read-only token per role to enumerate the full existing selected repository scope without repository narrowing, and confirms revocation before a safe receipt
- **AND** unknown token issuance or cleanup never triggers retry or success, real keys/tokens remain outside agent context, and this separate metadata operation neither repeats Azure credential enrollment nor proves a live broker/runtime

#### Scenario: An Azure/public-control verification checkpoint completes
- **WHEN** both protected safe receipts bind the reviewed source/plan, exact private role/installation/repository scope and confirmed token revocation
- **THEN** onboarding records completion without repeating the consumed attempt, preserves original plan/registry inputs and records a separate private as-of snapshot
- **AND** that snapshot does not confer continuous scope, credential enablement/retrieval, live broker authority or native stage approval

#### Scenario: An operator-local enrollment is interrupted or its proof expires
- **WHEN** a possible credential write lacks a verified receipt or the code/bindings/runtime/proof lifetime no longer match
- **THEN** setup reports unknown or blocks before key input, preserves the original checkpoint and permits only read-only verification of that attempt
- **AND** another probe requires a new explicitly authorized attempt identity rather than silent resubmission or journal deletion

#### Scenario: A local ACL or disabled vault copy is mistaken for stronger isolation
- **WHEN** an adopter prepares per-user protected storage or disables a stored credential
- **THEN** README explains that administrators/same-user processes remain in the workstation trust boundary and vault disabling is not GitHub key revocation
- **AND** real key operations remain human-local, not agent tools or distributed cloud-lock guarantees

#### Scenario: An Azure provider is not registered
- **WHEN** a required service namespace is unavailable in the selected subscription
- **THEN** setup reports the exact prerequisite and waits for applicable authorization
- **AND** an RG-only plan does not silently register providers or expand permissions

#### Scenario: An approved credential uploader uses a secure ARM parameter
- **WHEN** the operator-local protected-file ingress writes an intended Key Vault secret
- **THEN** synthetic evidence first verifies redacted history, outputs and failure paths
- **AND** public vault access and VM policies remain unchanged
- **AND** control-plane write success is not private data-plane or runtime proof

#### Scenario: An additive preview has drifted or incomplete inputs
- **WHEN** compiler artifacts collide or are missing/swapped, private bindings drift, or native what-if has duplicate, missing, unexpected or non-create effects
- **THEN** setup blocks rather than reporting an accepted preview
- **AND** existing resource IDs compare case-insensitively while approval binds the reviewed immutable revision/blob, not platform-dependent worktree bytes

#### Scenario: A required security scanner is unavailable
- **WHEN** setup cannot run its required scanner
- **THEN** it reports not-run and any policy-permitted review exception without claiming a clean scan or weakening enforced protections
- **AND** resource-list/provider authorization does not replace the separate risk-acknowledged deployment decision

### Requirement: Tooling checks are task specific
Preflight SHALL assess Azure CLI, Fabric CLI, GitHub CLI/MCP, Microsoft Learn
MCP, and task-specific tooling where required. Rayfin tooling SHALL be checked
for Fabric app work rather than required for every data task. Product names,
authentication methods, and supported versions MUST be verified against current
official documentation before installation.

#### Scenario: A data pipeline task needs no Fabric app tooling
- **WHEN** the selected modules do not use Fabric apps
- **THEN** absent Rayfin tooling is marked not applicable rather than blocking the task

### Requirement: Provisioning and rights require an approved bootstrap plan
The system SHALL propose creation or reuse of only the GitHub, Fabric and
selected-profile Azure/Foundry resources or identities actually required, with
exact least-privilege grants. A human-authorized bootstrap
identity SHALL perform approved setup. Agents MUST NOT increase their own
rights, register alternate credentials, or reuse interactive human sessions.

#### Scenario: The deployment identity lacks a permission
- **WHEN** a worker encounters a missing grant
- **THEN** it stops and proposes a scoped permission change for human approval

### Requirement: Tenant changes require an explicit instruction
Enabling Fabric MCP exposure, Fabric apps, Rayfin-related capabilities, or
other tenant functions SHALL require both an explicit requested change and
approval by an authorized administrator. Discovery of a missing feature MUST
NOT automatically enable it.

#### Scenario: A tenant feature is disabled
- **WHEN** a task discovers that its required feature is unavailable
- **THEN** it reports the dependency and waits for an approved administrator operation

### Requirement: Workspace capacity is chosen by the adopter
The system SHALL collect and validate capacity selection for each workspace,
allow shared or distinct capacities, and preserve the user's choice. It MUST
check accessibility and workload compatibility before provisioning and MUST
NOT silently choose another capacity or assume a trial.

#### Scenario: All three workspaces use the same selected capacity
- **WHEN** the capacity supports the required workloads and is accessible
- **THEN** the installation can retain that mapping without demanding three capacities

### Requirement: Approval capability is verified before activation
Onboarding SHALL verify the actual chosen governance topology's repository
visibility, plan support, applicable reviewer policy, role restrictions,
secret/ref boundaries, trusted execution context and workload authentication.
Azure federation SHALL be checked when that identity route is selected, not
required for unrelated native model work. Public-control protection SHALL NOT
be inferred in a private caller. Account membership, repository admin access,
API configuration success and an empty environment list MUST NOT be considered
proof that a protected job can run.

#### Scenario: GitHub rejects the reviewer rule
- **WHEN** the API refuses a required protection for licensing or policy reasons
- **THEN** the installation stays inactive and reports the exact blocker
- **AND** it does not create an unprotected substitute

### Requirement: A clean independent installation proves reproducibility
Onboarding SHALL document supported platforms, pinned framework/template
versions, private installation parameters, owner/admin actions and observable
pause/resumption checks. Release acceptance SHALL include another clean project
using independent configuration and identities without core code edits or the
original installation's credentials, fixed paths or private kit. Proposed
scripts and manual process documentation SHALL NOT be described as a shipped
installer or actual second-adopter proof.

#### Scenario: A second project uses a different owner and workspace mapping
- **WHEN** it follows the documented selected-profile onboarding
- **THEN** those values are supplied through private installation configuration
- **AND** any unimplemented automation/manual step remains visible rather than being replaced by undocumented author intervention
