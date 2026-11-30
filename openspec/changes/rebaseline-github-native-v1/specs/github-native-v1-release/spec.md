## ADDED Requirements

### Requirement: GitHub-native delivery is the default v1 profile
The default v1 SHALL use configured GitHub Copilot Automations for bounded model
work, GitHub Actions for trusted orchestration/tests and separately approved
fixed deployment, and Fabric for data workloads. Foundry/private Azure agent
hosting SHALL NOT be mandatory dependencies or implicit provider fallbacks.
Actual provider/data-policy, platform, native control/credit and workload-access
requirements SHALL be verified before their corresponding live operations.

#### Scenario: An adopter selects native delivery without a Foundry deployment
- **WHEN** preflight evaluates the selected GitHub-native profile
- **THEN** Foundry model hosting is reported not applicable rather than missing
- **AND** required GitHub protections, budgets and Fabric access remain enforced

### Requirement: Repository reduction does not remove a required control boundary
The default distribution target SHALL be reusable pinned framework assets and
an adopter-owned private solution. A separate public control repository MAY be
required by an explicitly selected protection profile. Effective protection
SHALL be proved, not inferred from repository visibility, API configuration
success or importing a public reusable workflow.

#### Scenario: Private native reviewer protection is unavailable
- **WHEN** the actual selected plan cannot enforce a required reviewer policy
- **THEN** the affected operation stays blocked pending a supported approved topology
- **AND** no unprotected substitute is silently enabled or existing control repository retired

### Requirement: Reproducibility is a release acceptance condition
V1 SHALL deliver the selected source/Lakehouse/semantic-model/report outcome
and its bounded issue/spec/build/PR/validation lifecycle. A release SHALL include
version-pinned reusable assets, private installation parameters, supported
platform prerequisites, guided least-privilege bootstrap and explicit manual
owner/admin steps. Reproducibility SHALL be demonstrated in another clean
project with independent configuration/identities and no edits to core code or
dependency on the original installation's credentials, fixed paths or local kit.

#### Scenario: Installation works only with the author's repository identifiers
- **WHEN** another project cannot initialize without changing core source
- **THEN** reproducibility acceptance remains incomplete
- **AND** prior synthetic or same-workstation copy tests are not called independent installation proof

#### Scenario: A supported setup needs owner consent
- **WHEN** GitHub or the tenant requires a human-only registration/installation/admin action
- **THEN** onboarding pauses with exact safe instructions and observable completion checks
- **AND** it does not request secrets in chat, impersonate approval or claim zero-click setup

### Requirement: Product guidance distinguishes intended use from release evidence
The public overview SHALL explain the intended product, issue-to-delivery
process, human and agent responsibilities, private configuration ownership and
adoption steps for another organization. It SHALL distinguish intended working
behavior from implemented source/reference proofs and unproved live outcomes.
Installation scripts and packaged bootstrap SHALL remain explicitly future
work until implemented and verified; guidance SHALL NOT invent usable commands,
configuration schemas or a shipped installer.

#### Scenario: Another team reads the adopter guide before scripts are available
- **WHEN** it follows the documented conceptual setup and use process
- **THEN** it can identify its prerequisites, private project assets and human decisions
- **AND** manual or unimplemented steps are explicit rather than implied to be automated already

### Requirement: Current specification acceptance also authorizes bounded building
For the selected v1 policy, acceptance by the configured human of the exact
current specification SHALL also authorize its immutable bounded build without
a second human build click. Technical admission SHALL still verify identity,
revision/scope/effects, runtime/policy, freshness, limits and once-attempt state.
Feedback or changed scope SHALL invalidate affected acceptance. PR review/merge
and each exact-target deployment SHALL retain their separate human decisions.

#### Scenario: A current specification is accepted
- **WHEN** trusted admission verifies a fresh applicable spec/build acceptance
- **THEN** the corresponding bounded build may proceed without another human build command
- **AND** no merge or deployment authority is inferred

### Requirement: Retirement follows accepted delivery and reproducibility
Existing Azure resources, repositories, credentials, data and historical evidence
SHALL be preserved until working delivery and reproducibility are accepted.
Only afterward MAY an operator propose exact retirement effects with dependency,
retention, recovery and cost/risk evidence. An authorized human SHALL approve
that separate plan before deletion, archival or revocation. Existing budget,
mandatory shutdown and approved pause controls SHALL remain effective.
Routine short-lived token expiry/revocation and incident response SHALL retain
their own approved security policies rather than being postponed as retirement.

#### Scenario: Foundry is not used by the new native profile
- **WHEN** delivery or independent installation proof is still incomplete
- **THEN** Foundry resources and their evidence are not removed on that basis
- **AND** unnecessary paid execution remains subject to existing cost/pause policy

#### Scenario: A target date has passed
- **WHEN** an earlier readiness date or configured budget window expires
- **THEN** that event alone authorizes neither destructive cleanup nor extra spending
- **AND** later retirement still requires accepted delivery/reproducibility and exact human approval
