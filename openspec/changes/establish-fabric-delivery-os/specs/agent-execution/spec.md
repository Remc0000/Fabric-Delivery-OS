## Purpose

Run bounded tasks in the explicitly selected profile while keeping model
reasoning, authorization, and deterministic deployment separate. GitHub-native
is the v1 default; private Azure/Foundry hosting is optional.

## ADDED Requirements

### Requirement: Agent roles use explicit execution profiles
The system SHALL provide bounded discovery/specification, building, and review
profiles with explicit models, skills, tools, inputs, and output contracts.
The default GitHub-native profile SHALL use configured native model access and
credit controls. An explicitly selected Azure/Foundry profile SHALL use its
approved deployments and separate billing; GitHub credits MUST NOT be assumed
to fund direct Foundry calls. Missing Foundry SHALL NOT block a native-only
profile. Neither profile SHALL silently fall back to another provider.

#### Scenario: A role has no usable model deployment
- **WHEN** its selected native model or explicit Foundry deployment is inaccessible or unsupported
- **THEN** the task is blocked without silently changing provider or deployment

### Requirement: Agent personas are descriptive aliases, not authority
The documented crew SHALL use Bob for coordination, Wendy for specification and
architecture, Scoop for metadata discovery, Muck for data engineering builds,
Lofty for semantic models and reports, Dizzy for validation, Spud for independent
review, and Roley for operational preparation. These names SHALL describe target
responsibilities without claiming that the agents are deployed or their skills
installed. They SHALL NOT introduce runtime role identifiers, authenticated
identities, permissions, model deployments or pre-approved skill bundles.
The configured role/profile, immutable skill/tool snapshots and request bindings
SHALL remain authoritative. Personas SHALL NOT approve work, issue grants,
replace human acceptance or perform autonomous deployment.

#### Scenario: An operator changes a display name
- **WHEN** a persona's nickname changes in documentation or a future interface
- **THEN** existing role/profile identifiers and immutable approved-run bindings remain unchanged
- **AND** no new permission, skill execution or deployment follows from the rename

#### Scenario: A reader inspects the crew and its skills
- **WHEN** the README lists persona responsibilities and intended expertise
- **THEN** it distinguishes documented target capabilities from installed and authenticated runtime capabilities
- **AND** validation and agent review remain evidence rather than human authorization

#### Scenario: The README illustrates the delivery crew
- **WHEN** the crew section displays the supplied concept artwork
- **THEN** it uses a repository-local image with descriptive alternative text next to the persona table
- **AND** its caption identifies the artwork as illustrative, with the table defining the documented personas rather than the image granting roles or permissions

### Requirement: Agent guidance is operator-configurable and run-bound
An operator SHALL be able to edit a role's instruction text and its ordered
allowed skill selections without changing agent implementation code.
Instruction text SHALL be represented by the existing runtime `instructions`
field; separate Markdown authoring files MAY be imported through the typed API.
Skill selection SHALL use the existing role profile/policy/resolver contract.
Documentation SHALL distinguish these supported inputs from unimplemented live
skill loading, automatic file reload and tool execution. Edited guidance SHALL
produce new configuration/skill bindings for a subsequent separately reviewed
run, never modify an existing approved request or grant tool/IAM authority.

#### Scenario: An operator improves an agent's instructions
- **WHEN** an operator imports edited UTF-8 guidance into a new runtime configuration
- **THEN** the existing runtime validates it and its worker digest changes
- **AND** already approved or running requests retain their original bindings

#### Scenario: A profile selects an unapproved skill
- **WHEN** the edited profile adds a skill outside its allowed policy
- **THEN** resolution is denied instead of downloading or enabling the skill
- **AND** the edit grants no tools, human approval or deployment authority

### Requirement: Workers have no ambient authority
Agent tasks SHALL run in isolated, clean execution environments without human
tokens, control-plane credentials, deployment credentials, inherited host
identities, shared privileged sockets, or reusable secrets from earlier jobs.
Untrusted generated code MUST NOT execute on a privileged control runner.

#### Scenario: Generated code tries to access production credentials
- **WHEN** a build task inspects its environment, host metadata, or shared storage
- **THEN** it cannot obtain a production or control-plane credential
- **AND** access attempts are recorded in private operational evidence

### Requirement: Tools enforce scope outside the model
The system SHALL validate tool requests against the role, request, resource,
and data policy in a trusted layer outside agent control. Repository writes
SHALL be mediated without exposing broad GitHub installation tokens to agents.
Prompt instructions and tool descriptions MUST NOT be the authorization boundary.

#### Scenario: An agent requests an out-of-scope repository write
- **WHEN** a tool call targets a control repository or an unrelated solution
- **THEN** the trusted tool boundary refuses it regardless of the model's rationale

### Requirement: Deployment is not an autonomous agent action
Deployment SHALL use fixed, reviewed orchestration with a separate identity per
target environment. It MUST consume only the approved package and permitted
parameters, and MUST NOT evaluate arbitrary solution or skill scripts with its
deployment credentials.

#### Scenario: A package contains an executable install hook
- **WHEN** that hook is not part of reviewed deployment orchestration
- **THEN** the deployment worker refuses to execute it with privileged access

### Requirement: Execution has visible bounds and failures
The system SHALL enforce configured finite time, tool-call, iteration, and
retry bounds and configurable cost/token controls. No financial cap SHALL be a
supported explicit configuration, not permission for unbounded loops.
Exhausted bounds and tool/model failures MUST produce a visible blocked or
failed state rather than success-shaped output.

#### Scenario: An agent repeatedly fails a validation
- **WHEN** its configured iteration bound is reached
- **THEN** it stops with evidence and the unresolved issue instead of looping indefinitely

### Requirement: Execution is reproducible and cancellable
Workers SHALL record their input and runtime snapshots and support cancellation
before additional effects. Completed or cancelled workers MUST NOT leave
credentials or persistent execution paths available for later requests.

#### Scenario: A request is cancelled while waiting to execute
- **WHEN** a queued worker claims the request
- **THEN** it observes cancellation and performs no authorized mutation
