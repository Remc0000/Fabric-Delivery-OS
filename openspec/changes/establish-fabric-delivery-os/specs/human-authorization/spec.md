## Purpose

Make human authorization an enforced boundary for first substantive work, building and deployment,
independent of agent instructions and private repository plan limitations.

## Implementation status

The human-authorized 2026-11-17 builds implement frozen manifest binding,
durable local single-use consumption, and a read-only native GitHub evidence
observer. Approval objects remain privileged trusted-adapter inputs. The observer
checks authenticated API history against a private registry but cannot convert
its observations into execution grants. A further dependent verifier now checks
official-JWKS OIDC signatures and exact configured signed workload context using
maintained JWT/crypto libraries, not inferred/default subjects. Its observations
also cannot issue grants: signed private inputs, native-review/grant integration,
exact runtime App provenance, and live installation federation are unproven.
Complete native protection verification (including administrative bypass),
identity separation, federation, cloud state, worker scheduling, and
per-deployment integration remain required and are not proven by these tests.
The current 2026-11-30 human assurance choice trusts explicit approval from the
configured GitHub account; supplemental WebAuthn and independently attested
reviewer login-method provenance are no longer requirements. Existing verifier
blocker strings and unsupported conversion APIs remain historical software
contracts, not proof that the new selected integration has been implemented.
Agent-proposal ingestion/authorization is not implemented; no automated issue
adapter may be enabled until the first-substantive-scope boundary below is enforced.
The authorized 2026-11-18 local dispatch continuation adds an atomic
grant/reservation/ready transaction and one non-reclaimable worker claim.
It authenticates no caller and supplies no live worker or evidence-to-grant join.

The separately authorized 2026-11-26 offline request/policy registry adds only
immutable proposed admission records, local policy replacement/revocation and
permanent input-drift denials. It authenticates no issue metadata, policy source
or human, records no ApprovalBinding and does not join authorization/dispatch.
The live issue adapter and all independent human gates remain unresolved.

## ADDED Requirements

### Requirement: Human roles are configurable from the first version
The system SHALL distinguish specification/build approver, implementation
reviewer, development deployment approver, test deployment approver, acceptant,
production deployment approver, and installation administrator. Policy SHALL
control allowed role combinations and required separation of duties.

#### Scenario: One-person pilot
- **WHEN** installation policy explicitly permits one person to hold every human role
- **THEN** that person can perform each separately recorded decision
- **AND** no role is assigned to an agent as a substitute

#### Scenario: An organization requires separation
- **WHEN** a proposed assignment violates mandatory role separation
- **THEN** installation or the affected operation is blocked with an explicit reason

### Requirement: Only authorized humans can approve
The system MUST accept approvals only from configured human identities for the
relevant action and installation. Another agent, a service account, a GitHub App,
an agent review, or a token impersonating a human MUST NOT satisfy this boundary.
Agent runtimes MUST NOT receive human approval credentials.

#### Scenario: Two agents agree
- **WHEN** a builder and a review agent both recommend release
- **THEN** release still waits for the required human decision

### Requirement: GitHub account approval needs no supplemental authenticator
The system SHALL accept the configured human account's explicit GitHub approval
as sufficient human decision evidence under GitHub's account authentication.
It SHALL NOT require a separate WebAuthn ceremony, YubiKey, passkey enrollment
or independent attestation of the person's GitHub login method. GitHub's own
account and organization authentication requirements SHALL remain unchanged.
The trusted integration MUST still authenticate the GitHub evidence, verify
immutable human identity and the exact frozen action/request/revision binding,
verify native run/gate/reviewer bindings for actions requiring that later gate,
enforce installed protection and deny stale or replayed use.
This choice accepts GitHub account/session assurance; it MUST NOT be described
as independently proving physical presence, hardware custody or login method.
Existing observation-only APIs SHALL retain their unsupported grant-conversion
behavior until a separately reviewed trusted integration is supplied.

#### Scenario: An authorized reviewer approves without an extra device
- **WHEN** authenticated GitHub evidence records the configured reviewer's explicit approval of the exact bound request through its required native gate
- **THEN** the human decision does not require supplemental WebAuthn or a separate security key
- **AND** other identity, input, policy, budget, stage and deployment gates still apply

#### Scenario: Login or issue creation is mistaken for build approval
- **WHEN** a person is logged in or has created an issue but has not approved the resulting build or deployment request
- **THEN** implementation and deployment remain unauthorized
- **AND** an eligible human-filed issue may still start the bounded initial analysis/specification profile automatically

#### Scenario: An agent supplies a claimed approval
- **WHEN** an agent submits a reviewer name, approval Boolean or unsigned approval payload
- **THEN** it cannot replace authenticated GitHub decision evidence or issue a grant

### Requirement: Authorization binds an immutable execution request
Every substantive request, including initial discovery/design on an agent-filed
proposal and later build/deployment requests, SHALL identify the installation, private
solution, unique request ID, action, input/specification or artifact digests,
target baseline, environment where applicable, policy revision, execution
profile, and applicable framework/tool/skill snapshot. Authorization MUST NOT
follow a mutable branch name or replaceable artifact reference.
For an eligible human-filed issue, authenticated issue creation combined with
the installed intake policy SHALL authorize the initial bounded analysis and
draft-specification profile without another human click. The trusted adapter
SHALL freeze immutable author/repository identity, exact issue revision, scope,
permitted effects, inputs and finite limits before dispatch. This SHALL NOT
require inventing a native review or bypassing a legacy unsupported conversion.
An agent-filed proposal instead requires the authorized human's explicit
initial scope decision through the trusted private request boundary.
Labels, assignment, structural validation, agent reviews, mutable issue text
or an unauthenticated author declaration alone MUST NOT authorize either route.
Approval of bounded discovery/design MUST NOT imply build or deployment
authority, and changed scope or revision SHALL invalidate affected prior grants.
For the selected GitHub-native v1 policy, the configured human's acceptance of
the exact current specification SHALL also authorize its corresponding immutable
bounded build without another human build command. Technical admission SHALL
enforce that combined binding, applicable limits, freshness and one-attempt
consumption. This SHALL NOT authorize merge, deployment, broader source access
or a changed specification. Historical document approvals SHALL NOT be replayed
as prospective build authority.

#### Scenario: Proposed issue has no human decision
- **WHEN** an agent-created issue requests investigation or implementation without an authorized human decision
- **THEN** new source access, discovery, design, build and deployment are denied
- **AND** permitted proposal creation alone does not move the request into an executable state

#### Scenario: An authorized human files a solution issue
- **WHEN** trusted GitHub ingestion authenticates the eligible human author and exact issue revision and the installed bounded intake policy admits the request
- **THEN** analysis and draft specifications start without a second initial approval click
- **AND** building, merging, deployment, data writes and new permissions are not authorized

#### Scenario: Initial approval covers discovery but not building
- **WHEN** an authorized human approves one exact bounded discovery revision
- **THEN** the grant applies only to its frozen scope and permitted effects
- **AND** specification acceptance, building and each deployment still require their applicable decisions

#### Scenario: An approved proposal is edited to widen access
- **WHEN** requested sources, scope, revision or effects differ from the approved immutable request
- **THEN** affected execution is denied and renewed applicable human approval is required
- **AND** the original issue approval cannot authorize the edited request

#### Scenario: Artifact content changes behind the same label
- **WHEN** an artifact label resolves to different bytes after approval
- **THEN** the execution is rejected as a request mismatch

#### Scenario: A current specification is accepted for its bounded build
- **WHEN** trusted GitHub evidence authenticates the configured human's acceptance of that exact spec/build request under the installed v1 policy
- **THEN** no second human build click is required
- **AND** changed scope invalidates affected acceptance while PR review and deployment remain separate

### Requirement: Native approval jobs execute in trusted public control
For actions requiring a separate native approval, on GitHub Free required-reviewer
jobs SHALL execute in the installation's public control repository. The system
MUST verify designated human reviewers,
trusted workflow/ref restrictions, and prevention of administrative bypass
before enabling execution. Agents MUST NOT administer these protections.

#### Scenario: A private caller imports a public workflow
- **WHEN** a private workflow calls a public reusable workflow
- **THEN** this alone does not count as a public control approval gate
- **AND** no worker for an action requiring that gate is authorized without the actual protected control run

#### Scenario: Control protection is weakened
- **WHEN** reviewers, visibility, trusted refs, or bypass settings diverge from policy
- **THEN** affected execution is disabled rather than falling back to an unprotected job

#### Scenario: An empty pending queue is mistaken for approval
- **WHEN** a run has no pending deployments but no matching approved native environment history
- **THEN** the read-only verifier rejects it rather than inferring a human decision from run success

#### Scenario: A mutable public name points to different authority
- **WHEN** a repository, workflow, environment, reviewer, branch, or revision differs from the private registered binding
- **THEN** native evidence is rejected even if display names or public request labels look unchanged

#### Scenario: Review history cannot identify the execution attempt
- **WHEN** the current native history does not attribute reviews to the requested rerun attempt
- **THEN** the bounded verifier rejects reruns and requires a newly registered run and request

#### Scenario: An API cannot prove a remaining mandatory protection
- **WHEN** administrative bypass or federation cannot be verified
- **THEN** read-only observations do not become an execution grant
- **AND** no caller-provided boolean clears that unsupported boundary

#### Scenario: An App installation credential uses GitHub's stateless format
- **WHEN** a trusted credential provider supplies a `ghs_` installation token containing JWT/base64url characters
- **THEN** the GET-only client forwards the opaque credential unchanged without assuming a fixed length or a legacy alphanumeric-only suffix
- **AND** personal/OAuth/user-token prefixes, malformed header input and expired credentials remain rejected; token syntax alone proves neither App provenance nor execution authority

#### Scenario: A valid GitHub signature has the wrong installation context
- **WHEN** a signed token has the wrong configured audience/subject, immutable repository/owner ID, workflow revision, ref, run/attempt, or environment context
- **THEN** workload identity verification is denied rather than accepting a generic GitHub-signed JWT

#### Scenario: Token or signing-key evidence cannot be trusted
- **WHEN** a JWT has an unsupported algorithm, invalid signature, invalid validity interval, unknown key, or stale/unavailable official JWKS
- **THEN** verification fails closed without a cached, token-provided, or alternate-origin key fallback

#### Scenario: A newer repository uses a different subject format
- **WHEN** installation policy has not explicitly recorded the actual exact subject
- **THEN** verification is blocked instead of guessing a legacy default subject

#### Scenario: Workload identity is mistaken for input or human authorization
- **WHEN** a token signs a registered run and environment but not the private manifest or native human decision
- **THEN** identity observations do not become an execution grant or private input-content proof
- **AND** native human provenance and one-time request consumption remain independently required

### Requirement: Every stage deployment requires separate permission
Build approval, code review, development approval, test approval, functional
acceptance, and production approval SHALL be distinct decisions. Every
deployment attempt to development, test, or production MUST have an explicit
grant for that action and target. Acceptance alone MUST NOT deploy production.

#### Scenario: Development was approved
- **WHEN** an approved development deployment succeeds
- **THEN** test deployment remains blocked until its own approval is granted

### Requirement: Approval is revocable and cannot be replayed
The system SHALL invalidate affected approvals when approved inputs, target
state, policy, or execution profile change. It MUST atomically claim a grant
for one execution attempt and reject duplicate deliveries, stale callbacks,
revoked requests, and reuse for another action. A retry of a mutation SHALL
require a new request and approval.

#### Scenario: A failed production operation is retried
- **WHEN** a previous production request has already been consumed
- **THEN** retry requires a new explicit production grant
- **AND** rerunning the old workflow cannot reuse its approval

#### Scenario: Concurrent callbacks claim one grant
- **WHEN** separate processes consume the same authorized request concurrently
- **THEN** at most one durable execution claim is committed
- **AND** the other callbacks are denied even after the store is reopened

#### Scenario: Approval expires while waiting for the store
- **WHEN** a callback acquires the claim lock at or after approval or request expiry
- **THEN** it commits no execution claim and permanently invalidates the request

#### Scenario: An observed change is reverted
- **WHEN** current trusted input, policy, target, or profile observations invalidate a grant
- **THEN** restoring the old observation does not restore that grant
- **AND** renewed authorization requires a new request

#### Scenario: A service stops after consuming a grant
- **WHEN** standalone consumption without the coordinated outbox commits, or a worker claim commits but execution does not start
- **THEN** restarting the service cannot consume the old request again
- **AND** recovery requires reconciliation and a separately authorized request

#### Scenario: Atomic ready work survives before its first worker claim
- **WHEN** grant, reservation and one ready entry committed together but no worker claim exists
- **THEN** the coordinator may perform its first claim only after fresh trusted revalidation before expiry
- **AND** this cannot consume the grant twice, duplicate the reserve or reclaim an existing worker attempt

### Requirement: Grants define operational side effects
Requests SHALL distinguish deploying definitions, loading data, scheduling
execution, replacing data, destructive changes, and recovery. The approved plan
MUST explicitly enumerate permitted side effects; deployment permission alone
MUST NOT imply permission to start arbitrary data-changing operations.

#### Scenario: Deployment omitted table replacement
- **WHEN** execution would replace a table outside the authorized effects
- **THEN** it stops and requests authorization for the additional operation

### Requirement: Control changes cannot be self-authorized
Agents MUST NOT change their effective permissions, role assignments, approval
policy, trusted runtime, or control workflows. Proposed framework and control
changes SHALL pass human review and a separately approved upgrade path.

#### Scenario: A solution proposes an alternative deployment workflow
- **WHEN** generated solution code includes a workflow that bypasses the control plane
- **THEN** that workflow has no usable execution credentials or privileged runner path
- **AND** the attempted deviation is reported privately
