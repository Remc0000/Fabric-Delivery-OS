## Why

On 2026-11-29 the human explicitly authorized code, specifications and local
tests of a real Microsoft Agent Framework/Foundry direct-model runtime. The
existing offline primitives do not supply that SDK adapter or prove live model
execution. A narrowly bounded trusted-host library makes the new software scope
explicit without turning earlier merges or typed claims into live authority.

## What Changes

- Specify a strict version-1 private runtime configuration and fixed SDK backend.
- Bind actual harness/adapter bytes and config to an existing manifest/profile/
  claim and exact prompt UTF-8 digest for an `analyze` request.
- Persist one exclusive fsynced execution-ID intent before binding validation or
  launch; retain burned failures, drift, expiry and cancellation without retry.
- Require one call, finite bytes/tokens/runtime, owned child-PID cancellation,
  complete provider-reported integer usage and private result/error files.
- Add read-only `preflight-runtime --config` and `preflight_runtime(config_path)`
  for strict config, exact five SDK metadata pins and worker-byte readability,
  retaining execution-disabled reports and fixed live blockers.
- Record current combined source validation of 347 passes and final installed-
  package verification of 110 passes outside checkout, both zero skips.
  Human/live acceptance remains pending; prior runtime-only snapshots are separate.

## Capabilities

### New Capabilities

- `bounded-agent-runtime`: Trusted-host, one-attempt direct-model invocation
  contract without tools, hosting, approval conversion or ledger settlement.

### Modified Capabilities

None. Broader isolated runtime, spend, authorization, skills and stage-delivery
milestones remain incomplete; no existing specification is promoted or archived.

## Impact

The parent owns Python implementation, SDK dependency selection/installation and
SDK tests; the helper owns independent runtime tests/fixtures. This documentation
slice owns only AGENTS, README, OpenSpec context, the runtime guide/change and
tightly related main checklist references. The baseline comes from readable
`src/fabric_delivery_core/agent_runtime.py`; unpredictable signature/schema
changes require parent coordination, not invented provider contracts.

Parent confirms the protected-feed install completed only in D: with
`agent-framework-core==1.26.0`, `agent-framework-openai==1.18.2`,
`azure-identity==1.25.3`, `openai==3.57.0` and `httpx2==2.16.2`, through the
user-confirmed `https://packagefeedproxy.microsoft.io/pypi/simple`. Actual SDK
source/signature inspection and ten real-SDK HTTP mock cases verify one guarded
POST/no redirects or 429 retry, no tools, `store: false` and `max_tokens` mapped
to `max_completion_tokens`. SDK tool choice none may be omitted on the wire;
the guard accepts missing/none only without tools, not a mandatory field.
Five execution APIs and the top-level preflight export are standard-library-only;
SDKs are an optional `runtime` extra. Main reports 347 combined source passes
without skips after separately scoped Silver corrections; runtime source is
unchanged. Prior runtime-only 299/62 snapshots and the earlier installed wheel's
31-case proof are historical. Final actual installed-wheel verification now passes
110 cases outside checkout, zero skips, with real pinned SDK and tests-only
PYTHONPATH. Seven implementation files match tested checkout/wheel zip bytes;
fresh import loads no optional SDK/Spark libraries and exposes runtime/preflight/
separate Silver APIs. Human PR review and all live proof remain pending.
Preflight creates no MI/client/
Agent/process, makes no network/model call and writes no state/ledger.

Authorization is **software/local tests only**: no provisioning, paid model
call, new permissions, Bronze change or private-pilot access. It is a Python SDK
library, not Foundry hosted-agent deployment; `azd` is absent and no azd workflow
or unapproved installer may run. Hosting, live identity/cancellation, native
authorization/ledger joins, tool policy and extra stages retain independent gates.
