## ADDED Requirements

### Requirement: Software authorization is not live authority
The runtime SHALL be a real Microsoft Agent Framework/Foundry direct-model
Python SDK library for the explicitly authorized 2026-11-29 code/specification/
local-test slice. It SHALL NOT infer provisioning, paid model calls, new rights,
Bronze changes, private-pilot access or Foundry hosted-agent deployment authority.

#### Scenario: Local software checks pass
- **WHEN** code inspection, synthetic tests or strict specification validation pass
- **THEN** live authentication, hosting, provider cancellation, native approval/
  ledger joins and deployment gates remain unproven and separately authorized.

#### Scenario: Hosted deployment tooling is unavailable
- **WHEN** a proposed Foundry flow requires azd, which is absent
- **THEN** no azd workflow or unapproved installer runs and the library scope is
  not silently replaced by hosted-agent deployment.

### Requirement: Strict private version-1 configuration
The runtime SHALL require exactly version-1 endpoint, deployment, explicit API
version, tenant ID, managed-identity client/object IDs, instructions and finite
input-byte/output-token/output-byte fields. It SHALL deny ambiguous JSON keys,
unsupported versions, invalid UUIDs/types and unknown/missing fields.
The endpoint SHALL be a canonical public-cloud `https://resource.openai.azure.com`
origin; private DNS SHALL preserve that origin. Input/output bytes SHALL be at
most 1,048,576 and configured output tokens at most 16,384.

#### Scenario: Alternate endpoint or fallback identity
- **WHEN** configuration uses an arbitrary/alternate host, path, port, trailing
  slash, implicit API version or parent/human Azure CLI/API-key environment fallback
- **THEN** execution denies rather than silently changing endpoint or identity.

#### Scenario: Instructions exhaust input space
- **WHEN** instruction UTF-8 bytes exhaust the input limit or instructions plus
  prompt exceed it
- **THEN** configuration or execution denies without launching a model call.

### Requirement: Trusted-host exact execution binding
`runtime_worker_digest(config)` SHALL bind canonical private configuration and
actual harness/adapter module bytes. `run_agent_once(manifest, profile, claim,
config, prompt, *, private_directory, cancellation)` SHALL be trusted-host-only,
never an agent tool. It SHALL require exact claim/manifest/profile digests,
request ID, execution profile and prompt UTF-8 input digest, action `analyze`,
and permitted effects including `model:invoke` and `private:result`.
The host SHALL authenticate authority and current private input policy separately.

#### Scenario: Worker or private input changes
- **WHEN** module/config bytes, prompt, manifest or profile differ from the
  supplied bound claim/manifest/profile
- **THEN** the attempt denies without rebinding an old approval or invoking a model.

#### Scenario: Typed claim presented as approval
- **WHEN** an agent constructs valid objects or asks to invoke the trusted-host API
- **THEN** object validity grants no authority and the host does not expose it as
  a tool, mint a grant or convert an observation to execution permission.

### Requirement: Exclusive intent burns each persisted attempt
After structural claim-ID and usable local-storage checks, the runtime SHALL
persist an exclusive fsynced execution-ID intent before binding/effect/expiry/
input validation or child launch. It SHALL refuse replay and retain persisted
failed, drifted, expired, cancelled or ambiguous attempts without refresh,
overwrite, retry, adoption or automatic recovery.

#### Scenario: Concurrent or repeated execution ID
- **WHEN** callers target the same execution-ID intent in authoritative storage
- **THEN** only exclusive creation can proceed and later callers deny replay.

#### Scenario: Validation fails after intent creation
- **WHEN** binding, effects, bounds, expiry or cancellation denies the persisted
  attempt
- **THEN** its execution ID remains burned and restored inputs do not revive it.

#### Scenario: Storage cannot persist the intent
- **WHEN** IDs/storage are invalid or exclusive intent persistence fails
- **THEN** no child launches and no durable-success or power-loss proof is claimed.

### Requirement: One fixed SDK request with explicit managed identity
The runtime SHALL use only the trusted fixed direct-model SDK backend with
explicit managed identity, no parent/human or Azure CLI fallback. It SHALL
require one call, runtime no greater than 1,800 seconds and configured output
tokens no greater than profile tokens. It SHALL NOT execute arbitrary code,
tools/functions, shell, MCP, Skills loaders, GitHub/Fabric effects or server-agent
creation. SDK retries SHALL be zero and redirects SHALL be refused. The real
Agent SHALL declare no tools and set SDK tool choice none; the HTTP guard SHALL
accept only missing/none wire `tool_choice` with no tools, because the SDK may
omit the redundant field. The guard SHALL bind actual origin/path/API version/
deployment/prompt/instructions, prohibit API keys and permit at most one POST.
SDK `options.max_tokens` SHALL map to wire `max_completion_tokens`, with
`store` false. Explicit-MI token context checks SHALL NOT be represented as
JWT-signature, native-grant or live-authentication proof.

#### Scenario: Unsupported call or tool budget
- **WHEN** a profile allows multiple calls, exceeds runtime bounds or instructions
  request extra tools, code or rights
- **THEN** invalid bounds deny and instructions cannot add execution capabilities.

#### Scenario: Selected dependency pins lack transport evidence
- **WHEN** selected package versions or SDK options have not been independently
  verified by the parent's resolved-version and fake-HTTP checks
- **THEN** actual SDK/version/wire enforcement remains pending, not declared proven.

#### Scenario: SDK omits redundant tool choice
- **WHEN** the real SDK omits wire `tool_choice` and declares no tools
- **THEN** the guard may accept that request, but denies any tools or tool choice
  other than missing/none; no mandatory wire-field claim is made.

#### Scenario: Transport changes the bound request or retries
- **WHEN** origin/path/API version/deployment/prompt/instructions drift, API keys
  appear, or a redirect/429/repeated POST would occur
- **THEN** the guard denies without redirect, retry or credential fallback.

#### Scenario: Managed identity token context is checked locally
- **WHEN** the provider checks AAD tenant/client/object/audience/lifetime context
  and closes owned credentials/HTTP resources
- **THEN** this remains local context/lifecycle evidence, not JWT-signature
  verification, human approval or installed-host/IAM/authentication proof.

### Requirement: Owned-process cancellation and private failures
The supervisor SHALL enforce claim/manifest expiry and finite local runtime,
observe cancellation, terminate only the owned child PID and deny success on
cancellation, lateness, malformed response or unconfirmed termination.
Payload/result/error files SHALL remain private, with no public model output
or raw provider errors. Host ACL/reliable-local-filesystem checks SHALL be
prerequisites; the process SHALL NOT be described as a security sandbox.

#### Scenario: Cancellation or deadline races with completion
- **WHEN** cancellation or expiry occurs before accepted completion, including
  final-response handling
- **THEN** no success is reported and the attempt remains burned, without retry,
  refund or assumed server-side cancellation.

#### Scenario: Child kill leaves remote outcome unknown
- **WHEN** local termination completes but provider computation/billing is unknown
- **THEN** private reconciliation pauses without claiming invoice or server-stop proof.

#### Scenario: Private storage protection is not established
- **WHEN** host ACLs, authoritative directory retention or reliable local storage
  semantics are unverified
- **THEN** live activation remains blocked; file modes/fsync do not establish
  Windows ACL, distributed, cloud or power-loss durability guarantees.

### Requirement: Complete usage and bounded private results
Success SHALL require nonempty text and provider-reported input/output/total
tokens as exact nonnegative integers no greater than `2**63 - 1`, with total equal
to input plus output. Missing/estimated/boolean/float/inconsistent usage SHALL
deny as unknown, never default to zero. UTF-8 output bytes, configured output
tokens and post-response profile total tokens SHALL be checked before success.

#### Scenario: Missing or malformed usage
- **WHEN** any required usage is absent, wrong-typed or inconsistent
- **THEN** the result denies without fabricating usage, success or settlement.

#### Scenario: Response exceeds token or byte limits
- **WHEN** response text/output tokens/profile total tokens exceed bounds
- **THEN** success denies and the documentation does not describe post-response
  denial as a hard total-token or infrastructure/invoice cap.

#### Scenario: Truncated or unencodable output
- **WHEN** generation is truncated or output contains an unpaired surrogate
- **THEN** success denies and a closed failure reason is persisted without raw
  provider/encoding errors.

### Requirement: Optional SDK verification stays distinguishable
The five base runtime APIs SHALL remain standard-library-only exports. SDKs SHALL
belong to the optional `runtime` extra. Missing-extra SDK test skips SHALL emit a
visible message and SHALL NOT be counted as passing SDK evidence.

#### Scenario: Focused SDK environment has no skips
- **WHEN** the parent reports 31 focused passes, comprising 21 core cases including
  three Windows spawn cases and ten real-SDK HTTP mock cases with no skips
- **THEN** that focused local evidence is recorded without inferring live provider
  authentication/cancellation, host proof or human acceptance.

#### Scenario: Full suite and installed wheel pass locally
- **WHEN** historical pre-runtime-preflight evidence reports 278 unittest cases
  passed without skips/model/
  cloud calls and all 31 runtime cases passed against the actual wheel installed
  in D: outside the checkout, with five exports and unchanged offline CLI help
- **THEN** local regression/packaging proof is recorded without adding a live
  command, changing the source contract or clearing human PR review and live
  host/IAM/MI authentication/server-cancellation gates.

### Requirement: Read-only local runtime preflight
The existing `fabric-delivery` executable SHALL expose `preflight-runtime
--config <private-file>`. The top-level exported `preflight_runtime(config_path: str | Path)` SHALL
return an OfflineReport subclass checking only strict private version-1 config,
exact metadata pins for core 1.26.0, OpenAI provider 1.18.2, azure-identity 1.25.3,
openai 3.57.0 and httpx2 2.16.2, and actual worker snapshot readability.
It SHALL instantiate no MI/client/Agent, spawn no process, make no network/model
call and write no state/runtime intent/ledger. Reports SHALL retain schema 1,
scope offline_only, execution_enabled false, live_execution unsupported and
boolean offline_checks_passed, with closed diagnostics and no private values.
CLI SHALL return 3 for all local checks passing and 2 otherwise, never live-ready 0.

#### Scenario: Local config metadata and bytes pass
- **WHEN** all three local checks are ready
- **THEN** offline_checks_passed is true and exit 3 retains all fixed blockers:
  actual_managed_identity_and_model_authentication_unproved,
  current_input_policy_native_claim_and_freshness_unproved,
  private_host_and_acl_unproved, ledger_scheduling_and_usage_joining_unproved,
  sdk_origin_and_supply_chain_unproved and unloaded_expertise_unproved.

#### Scenario: Invalid path config metadata or snapshot
- **WHEN** config input is unsupported/unreadable/malformed, exact SDK metadata
  is missing/mismatched/unusable or actual worker bytes are unreadable
- **THEN** local checks do not pass, exit 2 is returned and no credential fallback,
  private output, network call, intent consumption or ledger write occurs.

#### Scenario: Focused preflight proof is not final integration evidence
- **WHEN** the helper reports 19 preflight tests passed after historical 278
  full-suite/31 installed-wheel runtime passes
- **THEN** preflight evidence is recorded separately; combined source and installed-
  wheel results require their own evidence and cannot establish human/live acceptance.

#### Scenario: Integrated focused runtime and operator suite passes
- **WHEN** main reports 62 integrated focused passes with zero skips, comprising
  21 core, ten real-SDK HTTP mock, 19 preflight and 12 operator cases
- **THEN** those results and the top-level preflight export are recorded without
  replacing historical 278/31 results with an unverified final combined full-suite/
  wheel total or clearing human/live gates.

#### Scenario: Standalone runtime regression snapshot passes
- **WHEN** main reports 299 standalone runtime regression passes with zero skips,
  excluding ongoing independent Silver tests, after correcting the custom stdin
  runner's Windows spawn failure to ordinary python -B -m unittest module execution
- **THEN** that snapshot is recorded without implying a source-code fix, combined
  runtime-plus-Silver coverage, human/live acceptance or rebuilt-package proof;
  final rebuilt-package installed verification requires separate actual results.

#### Scenario: Corrected combined source suite passes
- **WHEN** main reports 347 combined source cases passed with zero skips after
  separately scoped Silver corrections, while runtime source remains unchanged
- **THEN** current combined source validation is recorded without claiming
  installed-wheel, human or live proof solely from source tests; installed results
  require separate evidence, distinct from historical
  runtime-only 299/62 snapshots and 31-case wheel evidence.

#### Scenario: Final actual installed package passes
- **WHEN** main reports 110 installed-wheel passes, zero skips, outside checkout
  with tests-only PYTHONPATH and real pinned SDK, seven implementation files
  match tested checkout/wheel bytes and fresh imports load no optional SDK/Spark
  libraries with top-level runtime/preflight/separate Silver exports available
- **THEN** final local package verification is recorded without clearing human
  PR acceptance, SDK supply-chain, host/IAM, live identity/model or server-
  cancellation gates.

### Requirement: No automatic authority or accounting integration
The runtime SHALL NOT automatically settle spend, complete an outbox, create/
consume grants or refund reservations. Installed-host/tool-policy proof, native
human authorization/input/ledger joins, live Foundry authentication/cancellation
and extra stages SHALL retain separate gates.

#### Scenario: Valid private result exists
- **WHEN** the runtime returns a complete locally validated result and digest
- **THEN** it establishes no human approval, independent billing meter, ledger
  completion or platform readiness and cannot trigger unapproved later stages.
