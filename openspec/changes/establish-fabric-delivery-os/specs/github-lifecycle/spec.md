## Purpose

Keep user intent, approved specifications, delivery work, and feedback linked in
GitHub without allowing process automation to replace human decisions.

## ADDED Requirements

### Requirement: Issues belong to the responsible product
The system SHALL accept solution requests in the private solution repository and
framework defects or improvements in the framework repository. It MUST preserve
links between related work without copying private details into public issues.

#### Scenario: A solution exposes a framework defect
- **WHEN** a private solution task identifies a reusable framework defect
- **THEN** a proposed public issue contains only sanitized framework information
- **AND** the private issue retains the detailed reproduction and linkage

### Requirement: Agent-created issues are proposals, not work authorization
An agent MAY create proposal issues from observations already authorized for
its current work, without a build grant for the proposed work, only where
repository/visibility policy permits issue creation. Public framework proposals
SHALL contain sanitized reusable information; solution details SHALL remain in
the allowed private solution repository. Proposal creation MUST NOT grant new
source access, discovery, design, implementation or deployment authority.
New agent-filed requests SHALL remain proposed/awaiting approval until an
authorized human approves the exact first substantive requested scope and
revision through the existing immutable human-authorization boundary.
Author identity, labels, assignment, validation, another agent's review and
mutable issue text alone MUST NOT be interpreted as approval.

#### Scenario: An agent proposes an improvement
- **WHEN** an agent files an allowed issue from already authorized observations
- **THEN** the issue remains proposed/awaiting approval with no execution started
- **AND** no new metadata/source access, investigation or design is performed for that proposal

#### Scenario: The agent labels its proposal approved
- **WHEN** an agent adds an approved label, assigns itself or receives another agent's approval
- **THEN** the trusted boundary still denies substantive work without the authorized human decision
- **AND** mutable issue status cannot create an execution grant

#### Scenario: A trusted caller admits a proposal into the offline registry
- **WHEN** immutable local policy, private issue revision and manifest checks pass
- **THEN** the record remains proposed and no execution grant or new source access follows
- **AND** local storage does not prove authenticated issue ingestion, current private inputs or a human decision

#### Scenario: A private observation motivates a public proposal
- **WHEN** an agent has permission to file a reusable framework improvement
- **THEN** it includes only sanitized public information in the permitted repository
- **AND** it does not copy private source details or discover more data to strengthen the proposal

### Requirement: Human-created issues automatically start bounded specification work
An issue created by an authorized human in a configured repository SHALL start
analysis and draft specifications automatically under the installed intake
policy, without a second initial approval click. The trusted adapter MUST
authenticate GitHub origin and immutable human/repository identity, freeze the
exact issue revision, and bind permitted inputs, metadata/repository reads,
proposal outputs, model/runtime profile and finite cost/time/token limits.
Initial outputs MAY include private clarification comments and draft
specifications in a proposal branch/PR where policy permits. This SHALL NOT
authorize implementation-code/config changes, merge, deployment, Fabric data
writes, extra access or source-record/secret disclosure to models. Agent/App
authorship, labels or untrusted events MUST NOT inherit this human-issue route.
Duplicate delivery, edits, revocation and prior attempts MUST be checked against
immutable request state rather than mutating or replaying approved work.

#### Scenario: A human asks for a pipeline improvement
- **WHEN** trusted intake admits the configured human's exact issue under the bounded initial policy
- **THEN** an agent analyzes permitted context and proposes draft specifications without asking for permission to begin that analysis
- **AND** it waits for the applicable spec/build approval before implementing the change

#### Scenario: The issue lacks business detail
- **WHEN** the issue does not supply enough intent to finalize a specification
- **THEN** the agent asks focused questions and labels assumptions in a draft
- **AND** it does not infer extra access, business definitions or build approval

#### Scenario: An agent files an otherwise identical issue
- **WHEN** the authenticated issue author is an agent or App rather than an authorized human
- **THEN** the request follows the existing proposal/explicit-human-scope route
- **AND** it cannot authorize its own analysis by changing labels or content

### Requirement: Discovery precedes implementation
Only within an applicable human-authorized discovery/design scope and existing
data-access policy, the system SHALL discover relevant source metadata, existing artifacts, code,
dependencies, and policies before proposing OpenSpec changes. It MUST ask for
missing intent and distinguish observations, assumptions, and proposed business
definitions. Drafting a specification MUST NOT start implementation.

#### Scenario: Business meaning is unknown
- **WHEN** column names suggest a metric without an approved definition
- **THEN** the agent proposes a definition and records its assumptions for review
- **AND** it does not treat the proposal as an accepted business rule

### Requirement: Human checkpoints govern the lifecycle
The system SHALL track the initial human-issue/policy admission or explicit
agent-proposal scope decision, specification review, authorized building, implementation
review, separately authorized deployments, functional acceptance, and delivery.
For the selected GitHub-native v1 policy, acceptance of the exact current
specification SHALL also authorize its corresponding immutable bounded build,
without another human build click. Technical admission SHALL still bind scope,
revision, permitted effects, identity, runtime/policy, finite limits, freshness
and one-attempt state. A generic approval of a document without those bindings
SHALL NOT authorize execution. Specification/build acceptance MUST NOT authorize
merge or deployment.
Initial proposal approval SHALL NOT waive the later specification, build,
implementation-review or independent stage-deployment decisions.
For eligible human-filed issues, the initial scope decision is authenticated
issue creation under the installed bounded policy, not another approval dialog.

#### Scenario: A human approves bounded discovery only
- **WHEN** an authorized human approves the exact frozen revision for a bounded metadata investigation
- **THEN** only that investigation and its enumerated effects may execute under applicable access policy
- **AND** implementation and deployment remain blocked pending their separate applicable approvals

#### Scenario: The current specification and its bounded build are accepted
- **WHEN** the configured human accepts the exact current specification under the installed v1 policy and technical admission verifies its corresponding bounded request
- **THEN** that build may start without a separate human build command
- **AND** implementation review/merge and each deployment still require their own decisions

#### Scenario: A generic document approval lacks an executable binding
- **WHEN** a comment or review cannot be bound to the exact current spec/build request
- **THEN** implementation remains blocked with the missing binding reported
- **AND** the system does not manufacture a grant from document status

### Requirement: Review and feedback remain attached to a revision
The system SHALL link implementation pull requests to their issue and approved
specification revision. Agents MUST NOT approve or merge their own work.
Rejected specifications or acceptance results SHALL return the task to the
appropriate earlier step without discarding the feedback.

#### Scenario: Acceptance feedback changes the requested behavior
- **WHEN** feedback requires behavior outside the approved specification
- **THEN** the specification is revised and returned for human approval
- **AND** the old approval does not authorize the changed build

### Requirement: Evidence distinguishes progress from authorization
The system SHALL record request state, approved inputs, artifact digests,
framework and skill versions, model deployment, checks, actors, and stage
outcomes in private evidence linked from GitHub. A passed check, completed
OpenSpec artifact, agent recommendation, or issue closure MUST NOT be an approval.

#### Scenario: Document validation passes
- **WHEN** a specification passes structural validation
- **THEN** the issue reports validation separately from its human approval state
- **AND** the platform does not start a build solely because validation passed

### Requirement: Concurrent and resumed work preserves request identity
The system SHALL isolate independent requests and serialize conflicting
mutations of the same target. Resume operations MUST recheck request state,
authorization, and drift. Waiting for human input MUST NOT require an idle
agent worker to remain running.

#### Scenario: A delayed run resumes after its target changed
- **WHEN** a pending request resumes against a different target baseline
- **THEN** the platform stops for impact assessment and renewed authorization
- **AND** it does not silently rebase the approved operation
