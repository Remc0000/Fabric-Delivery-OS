## ADDED Requirements

### Requirement: Strict complete declared human assignments
The system SHALL provide immutable declared schema-1 installation role policy and
assignments for specification/build approver, implementation reviewer, development
deployment approver, test deployment approver, acceptant, production deployment
approver and installation administrator. The system MUST require exactly one
assignment per known role, explicit matching installation identifiers and every
schema field without defaults. JSON MUST reject unknown, missing or duplicate
fields, unknown roles, wrong shapes, nonfinite constants and unsupported schemas.
Declarations MUST use the core canonical JSON form and be bounded to 64 KiB.

#### Scenario: Complete declaration is supplied
- **WHEN** all seven known roles have exactly one structurally valid assignment and matching explicit schema-1 policy
- **THEN** the declaration can be parsed and canonically bound without installing anything
- **AND** nested assignment records and policy remain frozen

#### Scenario: Declaration is incomplete or ambiguous
- **WHEN** a role or field is missing, repeated or unknown, or schema version is a Boolean rather than integer 1
- **THEN** parsing or construction is explicitly denied without inferring defaults

### Requirement: Human kind remains an unverified assertion
The system MUST reject declared agent, service-account, bot and GitHub App
principals for human roles. Accepted references MUST assert literal human kind
and supply a positive signed-64-bit numeric GitHub user ID, excluding Booleans,
strings and floats. Acceptance SHALL NOT imply authenticated human identity,
credential provenance, native role membership or verified effective permissions.

#### Scenario: Nonhuman principal or Boolean reference is supplied
- **WHEN** an assignment declares a nonhuman principal or uses true as its numeric identity
- **THEN** that assignment is denied

#### Scenario: Caller asserts human kind
- **WHEN** a positive numeric reference is supplied with literal human kind
- **THEN** only the declared reference structure is checked
- **AND** authentication remains unknown even if the caller's assertion is false

### Requirement: Explicit configurable separation of duties
The system SHALL support solo policy with explicitly empty required pairs and
separated policy with explicitly nonempty required pairs. Solo SHALL permit a
single declared human to hold all roles. Separated SHALL enforce different
declared human IDs only for the explicitly supplied role pairs. Self-pairs,
unknown roles, duplicate unordered pairs and contradictory profile/pair policies
MUST be denied. The validator MUST recheck structure and explicitly deny every
required-pair conflict before returning a valid report.

#### Scenario: Solo human holds all roles
- **WHEN** solo policy explicitly supplies no separation pairs and one declared human holds all seven roles
- **THEN** local declaration validation succeeds without requiring different humans
- **AND** no work decision or initiating-human approval is recorded or verified

#### Scenario: Organization separates selected roles
- **WHEN** all explicitly required pairs have distinct IDs but other roles share IDs
- **THEN** local declaration validation succeeds without a guessed all-unique rule

#### Scenario: Required separation is violated
- **WHEN** any explicitly required pair shares the same declared human ID
- **THEN** validation raises an explicit separation-conflict denial and returns no valid report

### Requirement: Declaration validation never enables execution
Every successful report MUST remain declared-valid and offline-only, with
execution_enabled false, authentication unknown and live execution unsupported.
Declaration construction, JSON parsing, digests and reports MUST NOT approve
work, issue grants, write ledgers, register policy, call remote services, prove
live readiness or implement full installation bootstrap. Diagnostics SHALL omit
private supplied identifiers.

#### Scenario: Local declarations pass validation
- **WHEN** complete assignments satisfy every configured separation
- **THEN** the report carries only the declaration digest and inert status markers
- **AND** no authentication, authority, IAM or live readiness is claimed
