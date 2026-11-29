## ADDED Requirements

### Requirement: Bounded optional trusted API
The system SHALL provide the optional broker and external-handoff library APIs
described in the design without changing existing schemas/CLIs or authenticating
caller-created classes, booleans or JSON. Base package import SHALL load no SDK,
Spark, Requests, JWT or cryptography dependency; optional dependencies SHALL be
loaded only on use. Errors SHALL expose closed `ApprovalBrokerDenied.reason` codes.

#### Scenario: Base module imports without optional transports
- **WHEN** the base package or broker metadata API is imported without extras
- **THEN** no optional transport, crypto, SDK or Spark module is loaded
- **AND** importing does not contact a service or issue a grant.

#### Scenario: Explicit bound-record decoding
- **WHEN** a trusted caller constructs, decodes or inspects native/OIDC-bound records
- **THEN** reconstructing existing typed records may require their verification extras
- **AND** local decoding or inspection does not contact a service or issue a grant.

#### Scenario: Untrusted approval-shaped input
- **WHEN** a caller supplies approved booleans, constructed evidence or callback policies
- **THEN** these values confer no authentication or grant-issuer authority
- **AND** no public JSON-granting CLI or automatic issuer is exposed.

### Requirement: Strict immutable analysis registration
`ApprovalRunRegistration` SHALL bind a complete existing immutable private
request, registered control run and native/OIDC policies under schema version 1.
Only action `analyze`, exact effects `model:invoke` and `private:result`, and
environment/artifact `None` SHALL be accepted. `register` SHALL revalidate the
registry and return the registration digest while enforcing immutable request
ownership and unique repository/run/attempt association with attempt 1 only.

#### Scenario: First supported registration
- **WHEN** a trusted caller registers a current matching analysis request and first run
- **THEN** the complete private association and digest are durably stored
- **AND** no request, workflow dispatch or authorization grant is created.

#### Scenario: Broader scope or association reuse
- **WHEN** effects, action, target, policy or manifest mismatch, or a request/run is reused or rerun
- **THEN** registration is denied without replacing or adopting the prior association.

### Requirement: Strict schema and digest representation
Registration and joined observation SHALL provide strict `to_json`, `from_json`
and canonical `digest` representations. Duplicate, unknown or missing keys,
unsupported versions, wrong scalar/nested types and altered fixed execution
fields/blockers SHALL be rejected. Digests SHALL bind complete records but SHALL
NOT be represented as signatures or authentication.

#### Scenario: Complete round trip
- **WHEN** a valid schema-1 record is serialized and parsed
- **THEN** its complete fields and canonical digest remain identical.

#### Scenario: Approval-shaped JSON tampering
- **WHEN** JSON contains duplicate keys, Boolean integer values or `execution_enabled: true`
- **THEN** parsing fails closed rather than accepting an override.

### Requirement: Separate safe fifth-file storage
`SQLiteApprovalBrokerStore(path, registry, *, create=False, clock=None)` SHALL
use a separate private schema-1 SQLite file. Default opening SHALL validate an
existing file without creation, migration or repair. Explicit creation SHALL
exclusively create a fresh ordinary file on a local fixed drive and SHALL reject
roots, UNC/network/reparse paths, aliases and existing-file adoption.
Supported schema, physical identity and reliable local storage constraints
SHALL remain enforced.

#### Scenario: Explicit fresh setup
- **WHEN** a trusted caller selects an absent ordinary file in a supported private directory with `create=True`
- **THEN** only the new broker schema is created, separately from existing ledgers.

#### Scenario: Missing or unsafe default path
- **WHEN** default opening encounters a missing, replaced, aliased or unsupported file
- **THEN** it denies without creating, adopting or repairing state.

### Requirement: One-attempt fresh correlated observation
`observe(request_id, current, *, native_verifier, oidc_verifier, token)` SHALL
persist evaluating intent before existing native verification, signed OIDC
verification and native re-verification, in that order. It SHALL use stored
private policies, derive the OIDC registered-request association and revalidate
exact request/registry/policy/run bindings and freshness. It SHALL check actual
native observed API binding/digest drift, not treat collection times as drift.
Signed `jti` and token digest replay SHALL be durably denied.

#### Scenario: Successful bounded correlation
- **WHEN** both native observations agree in API bindings and signed OIDC matches the fresh private registration
- **THEN** the broker retains the original native and OIDC evidence and registry/registration digests
- **AND** observation time stays within the verification interval
- **AND** expiry is the minimum of both native expiries, OIDC expiry, manifest/current-policy expiry, registered dispatch time plus native maximum run age, and OIDC issued time plus maximum token age.

#### Scenario: Persisted observation exceeds verification-age ceiling
- **WHEN** decoding or revalidation encounters a join beyond its dispatch-age or token-age ceiling
- **THEN** it denies rather than allowing handoff to outlive the verification-age window.

#### Scenario: Drift, replay or interrupted verification
- **WHEN** native API bindings drift, registry changes, token/JTI repeats, verification fails or the process interrupts after intent
- **THEN** the attempt remains denied or unknown and cannot be retried or adopted
- **AND** no grant, reservation or READY row is produced.

### Requirement: Execution-disabled private evidence
`JoinedApprovalObservation` SHALL retain both original evidence objects,
registry/registration digests and bounded observed/expiry times. It SHALL expose
fixed `execution_enabled=False` and the ordered unique union of existing native
and OIDC blockers. Its `to_approval_binding` SHALL deny with
`broker_authorization_unsupported`; existing evidence conversions SHALL remain
unsupported. No raw JWT, API response, review comment or log SHALL be persisted.

#### Scenario: Joined observation cannot authorize
- **WHEN** correlation succeeds or a caller requests conversion
- **THEN** all existing blockers remain and conversion denies
- **AND** no human credential, bypass, App, private-input or live federation proof is inferred.

### Requirement: Existing externally authorized grant only
Trusted-only `approval_handoff.enqueue_external_approval` SHALL accept the store,
current request, `ApprovalBinding`, `DispatchProfile` and existing
`SQLiteRegistryDispatchStore`, and return only its `ExecutionReceipt`.
It SHALL require ALREADY externally authorized matching state in the existing
authorization database, not call its request registration or authorization APIs.
The approval SHALL bind exact joined digest, manifest, repository, workflow,
run, attempt and gate; its expiry and TTL SHALL not exceed joined bounds.
TTL SHALL mean remaining validity/not-after at handoff:
`now < approval.expires_at <= joined.expires_at`.
Approval time SHALL originate with the external issuer, never collection time,
and SHALL fall between request creation and current time. Historical approval
before collection SHALL NOT be denied merely because total duration since the
human decision exceeds the joined observation duration.

#### Scenario: Exact preauthorized handoff
- **WHEN** a trusted external issuer's existing authorization matches every fresh join/profile/request binding
- **THEN** one handoff may invoke the existing coordinator enqueue
- **AND** no grant is minted or worker/model invoked.

#### Scenario: Historical external human decision
- **WHEN** an exact externally authorized approval predates collection but meets request creation, current-time and remaining-expiry bounds
- **THEN** collection time is not substituted for approval time
- **AND** no retrospective approval-duration versus observation-duration restriction is added.

#### Scenario: Observation or wider grant substituted
- **WHEN** authorization is absent, any binding differs, approval is expired, or its not-after exceeds joined expiry
- **THEN** handoff denies without manufacturing, registering or authorizing a grant.

### Requirement: Intent-before-enqueue without five-file atomicity
Handoff SHALL require five distinct physical same-filesystem files and the same
registry. Fifth-file preparing intent SHALL commit before native four-file
enqueue atomically consumes the grant, reserves maximum spend and writes READY.
The broker SHALL persist prepared receipt only afterward. It SHALL NOT claim
five-file atomicity or end-to-end exactly-once external execution.

#### Scenario: Receipt recorded after coordinator commit
- **WHEN** the coordinator enqueue returns normally after preparing intent
- **THEN** the broker stores prepared receipt without claiming a worker ran.

#### Scenario: Failure after intent or lost receipt
- **WHEN** failure or crash occurs after intent, including receipt loss after committed enqueue
- **THEN** the broker preserves ambiguous unknown state with no retry, adoption or refund
- **AND** no automatic coordinator receipt lookup repairs the attempt.

#### Scenario: Completion committed before an exception
- **WHEN** observation or receipt completion commits before an exception surfaces
- **THEN** the attempt becomes unknown rather than adopting observed/prepared success
- **AND** bound metadata or receipt is retained without granting retry authority.

### Requirement: Conservative inspection and reconciliation
`ApprovalBrokerSnapshot` SHALL report registration, state, observation, reason
and receipt without presenting inspection as fresh readiness. States SHALL be
registered, evaluating, observed, denied, preparing, prepared and unknown.
Interrupted evaluating/preparing intents SHALL inspect as unknown. Restoration,
concurrent calls or reopening SHALL NOT reset consumed attempts.
Reconciliation SHALL require separate manual authorization and SHALL NOT be
automated by this software.

#### Scenario: Operator inspects an interrupted attempt
- **WHEN** an interrupted intent is reopened and inspected
- **THEN** it reports unknown and the operator must preserve all five files
- **AND** retry, adoption, reauthorization, reclaim and automatic refund remain unavailable.

### Requirement: Software evidence does not clear live gates
The guide and task evidence SHALL distinguish durable correlation and
external-grant software handoff from missing native-human authentication-to-grant
authority. Private authenticated ingress/source/policy/issuer, host IAM/storage,
human credential/bypass/App/private-input proof and live federation/runtime
approvals SHALL remain separate gates. Verification SHALL use only disposable
synthetic/mock state and SHALL NOT imply production authentication or activation.

#### Scenario: Static and synthetic checks pass
- **WHEN** document validation or supplied synthetic tests pass
- **THEN** only their actual software proof is recorded
- **AND** human review and live gates remain unchecked without separate evidence and authorization.
