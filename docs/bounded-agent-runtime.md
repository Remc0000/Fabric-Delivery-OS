# Bounded direct-model runtime

> **Optional Azure/Foundry profile.** This guide preserves the direct-model SDK
> implementation and its original scoped proof. It is not a prerequisite or
> fallback for [GitHub-native v1](github-native-v1.md). Existing source/API
> contracts remain unchanged; selecting native model work does not prove this
> separate host deployed, permit its retirement or authorize a paid call.

## Authorization and current evidence

On **2026-11-29**, the human explicitly authorized code, specifications and local
tests of a **real Microsoft Agent Framework/Foundry direct-model Python SDK
runtime**. The authorization excludes provisioning, paid model calls, new
permissions, Bronze changes and private-pilot access. It does not authorize live
model/source/Fabric calls or an installed agent platform.

This is a library runtime, not a Foundry hosted-agent deployment flow: no
server-side agent creation, hosting deployment or azd workflow is part of it.
`azd` is absent and no unapproved installer is permitted. The existing offline
operator and rehearsal remain execution-disabled.

| Evidence | Status |
| --- | --- |
| Core harness contract | Read from `src/fabric_delivery_core/agent_runtime.py` on the current feature branch; API/configuration baseline below |
| Installed/resolved packages | Parent-confirmed `agent-framework-core==1.26.0`, `agent-framework-openai==1.18.2`, `azure-identity==1.25.3`, `openai==3.57.0`, `httpx2==2.16.2` |
| Installation authority | User-confirmed protected feed `https://packagefeedproxy.microsoft.io/pypi/simple`; parent install completed only in a D: environment; no further installation is authorized here |
| Actual SDK contracts | Parent inspected installed source/signatures: real `OpenAIChatCompletionClient` from `agent_framework.openai`, `Agent(client=..., tools=None)` and caller-owned `AsyncAzureOpenAI` |
| SDK wire evidence | Ten real-SDK HTTP mock tests verify guarded request, one POST/no redirect or 429 retry, output-cap mapping and no tools; details below |
| Current combined source validation | Main reports 347 passed, zero skips, after separately scoped Silver corrections; runtime/adapter/preflight source unchanged |
| Historical actual-wheel evidence, before runtime-preflight integration | Built using only the confirmed protected Microsoft feed; force-installed locally with `--no-index --no-deps` in D:; all 31 runtime cases passed outside the checkout at `D:\tools\tmp`, five base exports available and unchanged `python -m` offline CLI help/no live command |
| Prior runtime-only source snapshots | 299 regression passes and 62 focused passes, zero skips; separate scopes, not current combined or final installed proof |
| Final actual installed-wheel verification | 110 passed, zero skips, outside checkout with tests-only PYTHONPATH and real pinned SDK: 31 core/SDK, 19 preflight, 14 operator, 46 separately scoped Silver |
| Package byte/import proof | Seven implementation files match tested checkout/wheel zip bytes; fresh package import loads no optional SDK/Spark libraries, with runtime/preflight/separate Silver exports available |
| Live MI authentication, installed host, server cancellation | Separately gated and unproven |
| Human implementation review/merge | Human squash-merged [PR #24](https://github.com/Remc0000/Fabric-Delivery-OS/pull/24) on 2026-11-29 at `baf300fb66cc5816c69c8d5c710743defeb80a36`; bounded software accepted, no live activation |

See the [proposal](../openspec/changes/build-bounded-foundry-agent-runtime/proposal.md),
[design](../openspec/changes/build-bounded-foundry-agent-runtime/design.md) and
[tasks](../openspec/changes/build-bounded-foundry-agent-runtime/tasks.md).
No PR #20/#21/#23 acceptance is newly asserted without independently verified
read-only metadata. Earlier human acceptances do not expand this scope.

## Frozen trusted-host API

The inspected core exposes:

```python
runtime_worker_digest(config: AgentRuntimeConfig) -> str

run_agent_once(
    manifest: ExecutionManifest,
    profile: DispatchProfile,
    claim: DispatchClaim,
    config: AgentRuntimeConfig,
    prompt: str,
    *,
    private_directory: str | Path,
    cancellation: threading.Event | None = None,
) -> AgentRuntimeResult
```

These are **trusted-host APIs, never agent tools**. The host must authenticate the
claim and authoritative manifest/profile/input provenance, enforce input policy,
verify storage, and obtain any separate live authorization. Constructing valid
objects or computing a digest proves no human approval.

`runtime_worker_digest` binds canonical private configuration plus actual bytes
of `agent_runtime.py` and `foundry_adapter.py`. It is not a hash of the entire
interpreter/dependency tree or proof of authentic installed packages. Freeze the
profile only against the final parent-reviewed modules. A later module/config
change invalidates the worker binding; do not patch an approved profile in place.
The parent must coordinate any unpredictable signature/schema changes before
changing this documented baseline.

The result contains private `text`, `input_tokens`, `output_tokens`,
`total_tokens` and `result_digest`. Its digest binds the canonical validated
response packet, not independent provider authenticity or financial settlement.
`RuntimeDenied.reason` is a closed runtime reason; raw provider errors and private
input/configuration must not enter public output.

The base package exports five standard-library-only runtime APIs:
`AgentRuntimeConfig`, `AgentRuntimeResult`, `RuntimeDenied`,
`runtime_worker_digest` and `run_agent_once`. SDK dependencies belong to the
optional `runtime` extra. Missing extras cause SDK tests to skip with a visible
message, not establish SDK proof; the full SDK environment had no focused skips.
The newly integrated `preflight_runtime` is additionally exported at package
top level; the earlier five-export wheel check is historical, not a new
installed-wheel assertion for this additional API.

## Strict version-1 private configuration

`AgentRuntimeConfig` is frozen. Its JSON representation requires exactly all
fields below, including `schema_version`; duplicate, missing or unknown JSON
keys are refused.

| Field | Contract |
| --- | --- |
| `schema_version` | Exact integer `1`, not boolean |
| `endpoint` | Lowercase canonical `https://resource.openai.azure.com` origin with a valid 1–63-character resource label; no path, trailing slash, port, userinfo, query, fragment, alternate suffix or arbitrary host |
| `deployment` | Explicit 1–128-character name; starts alphanumeric, remaining characters alphanumeric, `_`, `.` or `-` |
| `api_version` | Explicit `20YY-MM-DD` or that shape followed by `-preview`; shape validation is not provider support/calendar validation |
| `tenant_id` | Canonical nonzero UUID string |
| `managed_identity_client_id` | Canonical nonzero UUID string; explicit MI selection |
| `managed_identity_object_id` | Canonical nonzero UUID string; identity match requirement |
| `instructions` | Required nonempty text; UTF-8 bytes count toward the input bound |
| `max_input_bytes` | Exact integer 1–1,048,576; instructions alone must leave prompt space |
| `max_output_tokens` | Exact integer 1–16,384; no greater than the profile token bound |
| `max_output_bytes` | Exact integer 1–1,048,576; UTF-8 response text bound |

Only public-cloud Azure OpenAI hostname syntax is accepted. A private-DNS Azure
endpoint must preserve that same canonical origin; do not substitute a
`privatelink` URL or relax TLS/host validation. Syntax does not prove DNS,
private routing, region, model approval, deployment existence or access.
No real endpoint, deployment or identity values belong in this public guide.

## Read-only runtime preflight

The existing executable is `fabric-delivery`, verified from the project scripts
entry point and operator. The fixed new command and API are:

```powershell
fabric-delivery preflight-runtime --config "D:\PrivateInstallation\runtime.json"
python -m fabric_delivery_core preflight-runtime --config "D:\PrivateInstallation\runtime.json"
```

```python
preflight_runtime(config_path: str | Path) -> OfflineReport
```

The path is a placeholder private file, not supplied here. The API returns
`RuntimePreflightReport`, an `OfflineReport` subclass. It checks only:

| Check | A local ready result means |
| --- | --- |
| `config` | Strict version-1 private configuration parses; no identity/deployment authentication |
| `sdk` | Installed distribution metadata matches all five exact pins listed above; no SDK origin/supply-chain proof |
| `worker_snapshot` | Actual harness/adapter bytes are readable for the config-bound snapshot; no approved/current worker, expertise or execution proof |

The config read is bounded to 1 MiB, ordinary local files only; unsupported
network/device/link paths, invalid/missing config, missing/mismatched/unusable SDK
metadata or unreadable worker bytes deny local readiness. When config is invalid,
worker context is unknown. Diagnostics are closed statuses/reasons, not private
paths, config, identity values or worker digests. Path checks do not establish
host ACLs or hostile-replacement isolation.

The JSON report always retains `schema_version: 1`, `scope: offline_only`,
`execution_enabled: false`, `live_execution: unsupported` and boolean
`offline_checks_passed`. CLI exit **3** means all three local checks passed,
**never live-ready success**; exit **2** means at least one local check did not
pass. Both outcomes keep all six fixed `live_blockers`:

- `actual_managed_identity_and_model_authentication_unproved`
- `current_input_policy_native_claim_and_freshness_unproved`
- `private_host_and_acl_unproved`
- `ledger_scheduling_and_usage_joining_unproved`
- `sdk_origin_and_supply_chain_unproved`
- `unloaded_expertise_unproved`

Preflight does not instantiate MI credentials, SDK clients or Agents, spawn a
process, contact networks/models, or write runtime intents/state/ledgers.
It neither consumes an attempt nor authorizes later invocation. Metadata and
readable bytes cannot clear these blockers. Preflight and operator software
checks passed within the prior 62-case runtime-focused snapshot. Current combined
source validation reports **347 passes, zero skips**. Final actual installed-
wheel verification now reports **110 passes, zero skips** outside checkout;
that supersedes the earlier 31-case wheel proof, without clearing live blockers.

## One attempt, one fixed request

The host supplies an existing `DispatchClaim`; the runtime does not claim work,
mint a grant or settle spend. Runtime requirements are:

- Exact request ID and manifest/profile digests match the claim. The manifest's
  execution-profile digest matches the supplied profile, and its input digest is
  the SHA-256 digest of **prompt UTF-8 bytes alone**. Instructions are separately
  config/worker-bound, but `instructions + prompt` jointly count toward input bytes.
- Manifest action is `analyze`, with at least `model:invoke` and `private:result`
  permitted. Extra listed effects do not add implementations or permissions.
- Profile allows exactly one call, at most 1,800 seconds; configured output tokens
  do not exceed profile tokens. Runtime also respects claim/manifest expiry.
- Spawned child invokes only the trusted fixed SDK adapter. No generated code,
  arbitrary callback, function/tool execution, shell, MCP, Skills loader,
  GitHub/Fabric effects or server-agent creation is admitted.
- Explicit managed identity only; parent/human credentials, Azure CLI sessions
  and credential-chain fallback must not rescue a failed identity check.

### Parent-verified SDK and transport behavior

The real `OpenAIChatCompletionClient` uses caller-owned `AsyncAzureOpenAI` inside
`Agent(client=..., tools=None)`. Parent inspected actual installed SDK source and
signatures and exercised the real SDK stack against mock HTTP, not a substitute
SDK interface or paid endpoint.

The wire guard binds actual origin, path, API version, deployment and exact prompt/
instructions, rejects API-key use, permits at most one POST and refuses redirects
or retries after 429. SDK `options.max_tokens` maps to wire
`max_completion_tokens`; `store` is false. SDK tool choice is set to none, but
the SDK **drops redundant wire `tool_choice` when no tools are declared**.
Accordingly the guard accepts only missing or none `tool_choice` **with no tools**.
This is absence-of-tools enforcement, not a promise that the field is always sent.

Explicit MI client-ID selection and token-provider checks cover AAD `tid`,
`appid` or `azp`, `oid`, `aud` and lifetime context. These local context checks
are **not JWT-signature verification, native-grant proof or actual authentication**.
Human/API-key environment fallback is refused; credential and HTTP closure are
asserted in the local SDK tests. No live host/IAM, provider access or server
cancellation is proven by mock responses.

After canonical claim-ID and usable local-directory checks, the runtime writes
`runtime-<execution_id>.intent.json` exclusively and fsyncs it **before binding,
effect, expiry, input validation or child launch**. Thus a persisted attempt is
burned even when later checks deny it. Calls that cannot create an intent cannot
launch; invalid structural IDs/storage are not claimed to have persisted one.

Replay, drift, expiry, cancellation, timeout, provider/launch/storage failures
never justify refresh, overwrite, automatic retry or adoption. The execution ID
stays burned in that authoritative directory. Fresh directories are not a
permitted replay bypass; the host must prevent path substitution and retain
authoritative attempt state.

## Private files and cancellation

All runtime files stay in one protected private local directory outside Git:

- `.intent.json`: exclusive pre-launch binding checkpoint;
- `.payload.json`: private child response or allowlisted denial packet;
- `.result.json`: exclusive completed packet/digest or allowlisted failed reason.

There is no public-output channel for model text. Child stdout/stderr/logging and
telemetry suppression are defense in depth, not independently proven global
exfiltration prevention. Raw identity/provider exceptions must remain redacted.
ACLs, same-user access controls, local filesystem reliability and authoritative
directory retention are **host prerequisites**. File modes alone do not prove
Windows ACL isolation; file fsync is not directory durability, cloud storage,
power-loss/crash-recovery or distributed exactly-once proof.

The parent supervisor observes cancellation and monotonic/runtime plus wall
expiry bounds, terminates/kills only its owned child PID and refuses success on
cancellation, lateness or unconfirmed termination. Process separation is a
**deadline boundary, not a security sandbox**: it does not isolate credentials,
host identity endpoints, same-user access or malicious generated code.
Cancellation races and final-response handling require parent/helper negative
tests; an exit or local kill does not prove provider-side cancellation.

Pause on failure/ambiguity. Preserve files and reconcile privately under a new
explicit recovery decision. Never erase the intent, adopt a payload, resume the
old ID, launch a replacement or automatically refund an unknown remote outcome.

## Usage and cost limits

Successful packets require exactly private text and provider-reported input,
output and total token fields. All usage fields are exact integers, not booleans,
floats, estimates or absent values treated as zero. They are nonnegative and at
most `2**63 - 1`; total must equal input plus output. Malformed/empty responses,
unknown/inconsistent usage, oversized UTF-8 text, output-token excess or
post-response profile total-token excess deny success.
Truncated generation is not success. The unpaired-surrogate output failure was
fixed to persist a closed failure reason instead of leaking an encoding exception.

Parent's real-SDK HTTP mock evidence verifies the transmitted output-cap mapping
and no-retry/no-tools behavior above, not live provider compliance or invoices.
The combined input UTF-8 bound is not a tokenizer or provider overhead
bound. A **post-response total-token ceiling** detects a violation after a
potentially billable call; output and byte caps are not hard total-token,
infrastructure or invoice caps. Provider reports are not independently metered
invoice proof. Local cancellation cannot guarantee stopped server computation.

No result automatically settles the spend ledger, completes an outbox, issues/
consumes a grant or refunds a reservation. Authoritative native authorization,
registry/grant/spend/outbox joining and trusted usage reconciliation are separate
gated integration work. See [spend limits](spend-guardrails.md) and
[local dispatch](durable-dispatch.md).

## Local verification and remaining gates

Use existing approved local tools only. The documentation checks are:

```powershell
Set-Location D:\Fabric-Delivery-OS
openspec validate build-bounded-foundry-agent-runtime --strict --no-interactive
openspec validate establish-fabric-delivery-os --strict --no-interactive
git --no-pager diff --check -- AGENTS.md README.md openspec/config.yaml docs/bounded-agent-runtime.md openspec/changes/build-bounded-foundry-agent-runtime openspec/changes/establish-fabric-delivery-os/tasks.md
```

Relative Markdown targets in changed files must also resolve locally. Strict
OpenSpec checks document structure, not model-wire enforcement or security.
The parent owns code/SDK tests and the helper owns independent runtime tests.
Main reports **347 current combined source passes, zero skips**, after separately
scoped Silver corrections. Runtime source and its cap/store/no-tools/cancellation/
exclusive-attempt contracts are unchanged; prior 299/62 runtime-only snapshots
remain separate evidence. The first custom stdin-based unittest runner failed Windows multiprocessing
spawn; the corrected ordinary `python -B -m unittest` invocation with an explicit
module list passed. No runtime source fix was required. These supplied results
were not rerun by this documentation worker.
Final actual installed-wheel verification passes **110 cases, zero skips**,
outside checkout with tests-only `PYTHONPATH`, reusing the real pinned SDK:
31 core/SDK, 19 preflight, 14 operator and 46 separately scoped Silver cases.
`agent_runtime.py`, `foundry_adapter.py`, `runtime_preflight.py`,
`bronze_silver.py`, `silver_runtime.py`, `operator.py` and `__init__.py` are
byte-identical between wheel zip sources and tested checkout. Fresh installed-
package import confirms none of `agent_framework`, `azure.identity`, `openai`,
`httpx2` or `pyspark` are loaded; runtime/preflight/separate Silver exports exist.
This is local packaging/lazy-import proof, not complete supply-chain, private
host/IAM, live authentication or model/server-cancellation proof.
Human PR review remains pending. Keep later checks
unchecked: live MI authentication, installed host/ACL and tool policy, real
provider cancellation/accounting, authoritative native-approval/ledger joining,
and independent Dev/Test/Prod approvals. No archive or spec-root promotion is
authorized in this change.
