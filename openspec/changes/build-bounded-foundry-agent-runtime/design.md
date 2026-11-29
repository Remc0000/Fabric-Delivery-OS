## Context and scope

The 2026-11-29 human decision permits code/specifications/local tests of a real
Microsoft Agent Framework/Foundry direct-model Python library. It does not
permit provisioning, paid calls, new rights, Bronze changes or private-pilot
access. No server-side agent creation or Foundry hosted-agent deployment is
required. `azd` is absent; no workflow or unapproved installer may run.

This change records the inspected core and parent-supplied local SDK/test evidence,
not live provider behavior.
The parent owns code/dependencies/SDK tests, the helper owns independent tests,
and this slice owns documentation/specifications only. No archive or root-spec
promotion is included. Parent-reviewed final module bytes determine the binding.

## Decisions

### 1. Trusted-host entry point, not an agent tool

Freeze the inspected APIs:

```python
runtime_worker_digest(config: AgentRuntimeConfig) -> str
run_agent_once(
    manifest: ExecutionManifest, profile: DispatchProfile, claim: DispatchClaim,
    config: AgentRuntimeConfig, prompt: str, *, private_directory: str | Path,
    cancellation: threading.Event | None = None,
) -> AgentRuntimeResult
```

The result fields are `text`, `input_tokens`, `output_tokens`, `total_tokens`,
`result_digest`; failures expose only closed `RuntimeDenied.reason`.
Any unpredictable API/schema change must be coordinated with the parent before
updating the contract. No assumed OpenAI SDK signatures or response layouts are
invented here.
Scope/signatures remain unchanged per parent confirmation. Five base runtime
exports are standard-library-only; SDK dependencies are the optional `runtime`
extra. Missing extras yield visible SDK-test skips, not SDK proof.

The host authenticates claims, exact human scope/input provenance, current policy
and directory authority. Local object/digest consistency is not authentication.
The library does not claim the outbox, verify native reviews, issue grants,
join authorization/spend stores or settle/refund anything.

### 2. Strict private configuration and actual worker bytes

Config version 1 contains exactly endpoint, deployment, explicit API version,
tenant ID, managed-identity client/object IDs, instructions, input-byte/output-
token/output-byte limits and integer schema version 1. JSON rejects duplicate/
missing/extra fields. UUIDs are canonical and nonzero; integer booleans deny.

Endpoint is only a lowercase canonical public-cloud Azure OpenAI origin
`https://resource.openai.azure.com`, without paths/ports/queries/alternate hosts.
Private DNS must keep that origin. The restriction is syntactic, not routing,
region, access or provider support proof. API-version syntax is explicit, not
automatically chosen or proof that a deployment accepts it.

Input and output byte limits are 1–1,048,576; output tokens 1–16,384.
Instructions must leave prompt byte space. Config is private immutable reviewed
input; instructions and prompt together count toward input bytes while the
manifest's input digest binds prompt UTF-8 alone.

Worker digest binds canonical configuration and the actual module bytes of
`agent_runtime.py` plus `foundry_adapter.py`. This detects those changes, not
interpreter/dependency tampering or package provenance. Review/version verification
of the exact installed host remains separate. Never rebind an old approval to
changed modules/configuration.

### 3. Persist intent before validating or launching

Canonical claim IDs and usable non-UNC local directory are structural prerequisites.
The runtime then exclusively creates and fsyncs
`runtime-<execution_id>.intent.json` before checking exact claim/manifest/profile,
worker/input/effects/expiry/bounds or launching the process.

This intentionally burns persisted invalid/cancelled attempts as well as valid
ones. Exclusive creation refuses duplicate callers; no overwrite, adoption,
automatic refresh/retry or deletion is permitted. An attempt that cannot create
an intent cannot launch. Authoritative private directory retention is a host
requirement; path substitution is not an authorized replay escape.

The intent records schema/request/execution/claim IDs and manifest/profile
digests. Private payload and exclusive result files use the same prefix. Failed
results contain a closed reason; completed results contain validated text/usage
and its canonical packet digest. Storage failure may leave incomplete evidence;
do not invent a completed outcome or automatic recovery.

File fsync and exclusive open are bounded local primitives. They establish no
Windows ACL, directory fsync, cloud durability, distributed exactly-once or
power-loss proof. Host storage/ACL verification must precede later live work.

### 4. Fixed direct-model adapter and explicit identity

Require action `analyze`, permitted effects including `model:invoke` and
`private:result`, profile `max_calls == 1`, `max_runtime_seconds <= 1800`,
and configured output tokens no greater than profile tokens. Extra manifest
effects do not add supported actions. Claim/manifest/profile and prompt digest
must match; runtime uses the earlier claim/manifest expiry.

Spawn only the fixed trusted SDK backend: no generated code, caller-selected
callback, tools/functions, shell, MCP, Skills loader or GitHub/Fabric operation.
Use explicit MI only and check configured identity; no parent/human Azure CLI
session or default credential-chain fallback.

Parent confirms the user-approved protected-feed installation completed only
in D:, resolving core 1.26.0, OpenAI provider 1.18.2, azure-identity 1.25.3,
openai 3.57.0 and httpx2 2.16.2. Actual installed source/signatures establish
real `OpenAIChatCompletionClient` from `agent_framework.openai`, an actual
`Agent(client=..., tools=None)` and caller-owned `AsyncAzureOpenAI`.

The token provider checks AAD `tid`, `appid` or `azp`, `oid`, `aud` and lifetime
context for the explicit MI client ID. These checks do not verify JWT signatures
or native grants and do not prove live authentication. Human/API-key environment
fallback is refused; credential/HTTP closure is locally asserted.

Ten real-SDK HTTP mock cases verify the guard locks actual origin/path/API version/
deployment/prompt/instructions, rejects API keys, permits at most one POST and
refuses redirects/429 retry. SDK `options.max_tokens` maps to wire
`max_completion_tokens`, and `store` is false. SDK tool choice is none, but the
SDK drops redundant wire `tool_choice` when there are no tools; the guard accepts
only missing/none with no tools. Do not promise an always-present field or
equate mock wire evidence with provider compliance.

### 5. Process deadline boundary, not security sandbox

The supervisor uses monotonic runtime plus wall deadline, observes cancellation,
terminates/kills only its owned child PID, and rejects late/cancelled/malformed/
unconfirmed outcomes. Tests must cover cancellation races through final response
handling, not only a running child.

Process separation bounds local execution time; it does not isolate identity
endpoints, credentials, privileged shared state or untrusted code. Stdout/stderr/
logging/telemetry suppression and private response files reduce disclosure but
do not prove universal egress prevention. ACLs and safe hosting are prerequisites,
not supplied capabilities.

Provider-side computation/cancellation and invoice effects remain unknown after
a local kill. Preserve the attempt and pause for separately authorized private
reconciliation; no success, automatic replacement, settlement or refund.

### 6. Complete usage and honest cost limits

Success requires nonempty text and exactly input/output/total provider token
fields, each a nonnegative exact integer up to `2**63 - 1`; total equals input
plus output. Missing/boolean/float/estimated/inconsistent usage is unknown,
never zero. UTF-8 output byte bound, configured output tokens and profile total
tokens are rechecked; breaches deny success.
Missing usage and truncated generation cannot succeed. The unpaired-surrogate
output path was fixed to persist a closed failure reason.

The total-token ceiling is post-response detection, not a hard bill cap.
Input bytes do not bound tokenizer/SDK overhead; output tokens/bytes do not
guarantee total costs or infrastructure invoices. Provider-reported usage is
not independently trusted accounting. No automatic grant/outbox/settlement/refund
path exists in this contract. Existing ledgers require a separately reviewed
authenticated join and recovery protocol.

## Evidence, public exposure and remaining work

### Read-only offline runtime preflight

The new `fabric-delivery preflight-runtime --config <private-file>` uses the
existing verified project/operator executable, not a new live-runtime entry
point. `preflight_runtime(config_path: str | Path) -> OfflineReport` returns a
`RuntimePreflightReport` subclass. It reads bounded ordinary local configuration,
checks exact metadata pins for all five SDK distributions and checks actual
config-bound worker snapshot readability. Unsupported/unreadable/invalid input,
missing/mismatched/unusable SDK metadata or unreadable worker bytes deny local
checks; missing config leaves worker context unknown. Reports contain closed
statuses/reasons, not private config/path/digest values.

Schema remains 1, scope `offline_only`, execution enabled false, live execution
`unsupported`, with boolean `offline_checks_passed`. CLI exit 3 means local
checks passed but live execution is blocked; exit 2 means local failure. No MI/
client/Agent/process, network/model call or state/ledger write is made. No intent
is consumed; no approval, authentication or live readiness follows.

The six fixed blockers are:
`actual_managed_identity_and_model_authentication_unproved`,
`current_input_policy_native_claim_and_freshness_unproved`,
`private_host_and_acl_unproved`, `ledger_scheduling_and_usage_joining_unproved`,
`sdk_origin_and_supply_chain_unproved` and `unloaded_expertise_unproved`.
Metadata does not authenticate supply chain and readable worker bytes do not
prove approved/current inputs, host ACLs or loaded expertise. All remain blockers
even when every local check is ready. Preflight and operator checks passed in
the prior 62-case focused suite. `preflight_runtime` is exported at package top
level alongside the five execution APIs.

Public files contain reusable contracts, selected package pins and closed
status only. Actual endpoints, identities, claims, prompts, model text, raw
exceptions, private receipts and mappings remain private.

Local strict OpenSpec/link/whitespace checks prove document consistency only.
Main reports 347 current combined source passes without skips, after separately
scoped Silver corrections. Prior runtime-only 299/62 snapshots remain separate.
The historical protected-feed-built/local-installed wheel passed 31 runtime
cases outside checkout; it is not final rebuilt-package proof. This documentation
worker did not repeat tests/build/installations. Source cap/store/no-tools,
cancellation and exclusive-attempt contracts are unchanged. Human implementation
review/merge and live host/IAM/MI authentication/server cancellation remain pending.
The initial custom stdin-based
runner failed Windows multiprocessing spawn; ordinary `python -B -m unittest`
with an explicit module list passed without source changes. That runner failure
is disclosed, not treated as a runtime source defect or hidden test skip.
Final actual installed-wheel verification passes 110 cases, zero skips
(31 core/SDK, 19 preflight, 14 operator, 46 separately scoped Silver), outside
checkout with tests-only PYTHONPATH and the real pinned SDK. Seven implementation
files (runtime, adapter, preflight, Bronze-to-Silver compiler/runtime, operator
and package exports) match tested checkout/wheel zip bytes. Fresh import loads
none of agent_framework, azure.identity, openai, httpx2 or pyspark, while runtime/
preflight/separate Silver exports exist. This proves tested local packaging
and lazy imports, not live host/model execution, complete SDK supply chain or
human acceptance.
No PR #20/#21/#23 acceptance or readiness is inferred from this branch.

Later separately approved work includes installed-host/ACL proof, live explicit
MI authentication, real server cancellation/accounting, authenticated native
review/OIDC/input-to-grant joining, ledger coordination, mediated tool policy
and independent environment/stage acceptance. Broader main milestones remain
unchecked; no scope is silently promoted.
