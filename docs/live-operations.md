# Live operations and restart boundaries

The author's current pilot has explicit permission for Azure deployment/use
and live Fabric processing, within a separately recorded private budget and
expiry. These are pilot-specific permissions, not permissions
inherited by adopters. Each adopter supplies its own approved scope, budget,
identities, data classification and acceptance evidence.

Permission alone does not prove a deployed host, live Silver success,
authenticated native grants, code-execution isolation or complete OS readiness.
Detailed resource references, plans and receipts belong in the private solution.
Do not put source records, private contracts, prompts or credentials in public
repositories or expose source records to models without separate classification
and exposure approval.

## Provision and install

Preserve referenced resources. Verify compatible region/SKUs, quota and actual
prices; include compute, Windows licensing, persistent disks, networking,
monitoring and model consumption. Retain required exact-plan approval, local
IaC/security validation and risk-acknowledged additive deployment confirmation.
Do not substitute a budget alert or a local token reservation for an invoice cap.

The supported host needs ordinary durable local files. Azure temporary D:
storage is not an acceptable home for SQLite ledgers, immutable inputs, receipts
or installed code. Verify the actual mounted persistent disk and guest ACLs.
Use the [reviewed offline install/start assets](private-agent-host.md), exact
framework hash and approved wheels. Default preflight remains local-only;
its exit 3 is not a live-ready result.

## Overnight stop and restart

A normal start of an approved resource is permitted only when applicable policy
allows it and the approved time/cost window remains valid. Never disable a
shutdown schedule, change organization policy, escalate privileges after a
denial, or loop starts against a mandatory shutdown. Unknown policy or a denied
start blocks that resource; continue independent work instead.

For an exact, privately supplied approved VM ID, inspect before acting:

```powershell
az vm get-instance-view --ids $VmId --query "instanceView.statuses" --output json
```

If normal restart is permitted, the VM is stopped/deallocated, and the budget
window remains valid, one explicit start is:

```powershell
az vm start --ids $VmId
```

Do not interpret this as a worker-resume command. Read back power/provisioning
state and verify persistent storage, configuration and identity before further
work. The framework supplies no automatic Azure restart daemon or service
scheduler. A configured restart schedule is not proven by this guide.

## Resume observation, not effects

Inspect the recorded intent, known execution/job ID and terminal evidence:

| Recorded state | Safe continuation |
| --- | --- |
| No effect was attempted and all bindings are still valid | Prepare the separately approved next action; obtain genuine authority where the worker requires it. |
| Known job still running | Resume bounded observation of that same job; do not submit another. |
| Confirmed terminal result and complete usage | Verify the existing receipt and reconcile; do not rerun. |
| Consumed claim, lost receipt, unknown usage or uncertain cancellation | Preserve the burned intent/reservation and stop effects pending reconciliation. |
| Partial create-only Silver outputs or unexpected target collision | Preserve Bronze and existing outputs; no overwrite, adoption or automatic retry. |
| Expired budget, grant or input/profile binding | Stop new effects; a new approval is not a renewal of an old consumed attempt. |

Never regenerate immutable input or replace existing ledgers to make preflight
pass. SQLite files must remain on the supported single trusted host; the
separate broker file does not extend the four-file atomic transaction.
VM availability does not authenticate a native human approval or issue a grant.

## Fabric acceptance

Start with the explicitly mapped Dev target. Verify exact artifacts, current
Bronze snapshot/schema/count bindings, target collisions, declared quality
semantics, execution context and compute limits before create-only Silver
effects. Preserve every originally selected column. Record independent
validation separately from the executor's completion message; Bronze/Silver
equality does not establish original SQL-source fidelity.

Unspecified Test/Prod targets, unverified recovery, semantic models and reports
remain separate delivery work. A manual-owner Dev operation must not be labeled
as authenticated native agent delivery. Human PR review and release acceptance
are still required; agents do not approve or merge their own work.

### Current manual baseline evidence

One separately permitted read-only Dev notebook completed. Its exact persisted
definition and runtime binding were checked, and the parent independently
retrieved and verified the exit against the recorded notebook/job IDs, times,
plan and batch. All ten declared pinned Bronze table checks passed, including
type/order, counts, required values, proposed key/relationship policies and
unchanged source heads. The Silver namespace remained absent before and after.
This proves only that declared point-in-time baseline; original SQL fidelity
and source semantics remain unverified. No Silver write, native grant or
complete OS acceptance follows from it.

The generic scheduler result supplied completion status without an exit value.
The documented notebook-specific GET for that same known job returned
`properties.exitValue` and `jobType: execute`, whereas the generic result used
`jobType: RunNotebook`. Both responses were bound to the same IDs and times.
Do not normalize arbitrary envelopes, accept a completion status as validation,
or resubmit a job merely because an output field is missing. Preserve failed
reads and reconcile the retained evidence privately.
