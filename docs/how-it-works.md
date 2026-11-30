# How Fabric Delivery OS works

Fabric Delivery OS joins a specification-first process to bounded AI assistance
and controlled Microsoft Fabric execution. GitHub holds the durable record:
what was requested, which revision was accepted, what changed, who approved it,
what ran and how the outcome was checked.

> This is the intended product workflow, not a claim that today's source is a
> released end-to-end service. See the [active baseline](github-native-v1.md)
> for implementation, reproducibility and release gates, and the
> [adopter guide](adopter-guide.md) for manual preparation.

## From request to verified result

```mermaid
flowchart TD
    H["Authorized human issue: freeze revision, scope and limits"]
    P["Agent/App proposal"]
    Q["Authorized human decides exact initial scope"]
    A["Bounded analysis and draft current specification"]
    F["Feedback and revision"]
    S["Human accepts exact current specification AND bounded build"]
    B["Bounded implementation and tests"]
    R["Private PR: independent human review and merge"]
    D["Separate human approval: exact artifact, target, effects and attempt"]
    W["Fixed Fabric execution under target workload identity"]
    V["Independent evidence and validation"]
    O["Issue status and optional Teams update"]
    H --> A
    P --> Q
    Q -->|Authorized| A
    A --> F
    F -->|Revise| A
    F -->|Accept| S
    S --> B --> R --> D --> W --> V --> O
```

Denied, expired, changed or uncertain work pauses at its applicable boundary.
The diagram's arrows are not permission to skip a protection or repeat an effect.

### 1. An authorized human describes the problem

The human opens an issue in the configured private solution repository.
Installed intake policy authenticates the author and binds the exact issue
revision, allowed scope, inputs, tools, time and spend limits before work starts.
This automatically permits bounded analysis and draft specifications; it does
not permit implementation, merge, deployment, data mutation or new privileges.

An agent/App may propose an issue using already allowed observations. It cannot
bootstrap its own authority: an authorized human must first decide its exact
substantive scope. Labels, assignment and an authenticated session alone do not
authorize work.

### 2. Analysis produces an agreement, not a deployment

Agents investigate only approved metadata and inputs, identify unknowns, and
draft solution specifications in the private repository. A useful specification
states the desired behavior, non-goals, data contracts, acceptance criteria,
implementation boundaries, tests, risks and expected delivery effects.

People give feedback on linked revisions. The agent revises until the business
approver can accept the current version. A question or correction is not
acceptance, and an older accepted revision cannot authorize a different one.

### 3. One specification acceptance authorizes its exact build

The human decision explicitly accepts the exact current specification **and its
bounded implementation**. There is no separate build button or second build
approval in this intended experience. A merge of draft specification text,
passing document validation or a vague positive comment is not a substitute for
the recorded, revision-bound acceptance.

The decision binds the request, specification, permitted inputs and build scope,
policy and finite execution limits. Scope or revision drift invalidates affected
approvals; a new accepted scope is needed before changed work proceeds.

### 4. Agents implement; humans review the PR

GitHub Copilot Automations is the intended default for bounded model work.
Agents implement and test within the accepted specification, then propose a PR.
GitHub Actions runs controlled checks. Tests and agent review findings provide
evidence; they do not replace independent human review and merge.

Agents receive no human approval credentials and cannot self-approve or
self-merge. A change to behavior, permissions or targets outside the accepted
scope returns to specification review rather than being hidden in implementation.

### 5. Deployment is a separate, exact-target decision

After review and merge, an authorized human reviews a deployment proposal that
identifies the immutable artifact, exact Fabric target and baseline, allowed
effects, identity, validation, limits and recovery constraints. Approval applies
to that target and attempt—not every environment or every future run.

A fixed worker, orchestrated through controlled Actions, performs only supported
approved operations using the target's least-privilege workload identity.
Natural-language requests and model output are proposals, **not arbitrary
Fabric execution instructions**. Models do not hold deployment credentials.
Data loads, schedules, overwrite, deletion and recovery require explicit scope;
none follows merely from approving code.

Development, test and production mappings are adopter choices. There is no
automatic production promotion and no assumption that arbitrary new pipeline
templates already exist. An unsupported operation needs separately specified,
reviewed implementation before it can become a supported execution path.

### 6. Evidence establishes the result

An independent validation step checks the actual job and outputs against the
accepted criteria, not merely the worker's success message. Private evidence
links the issue, accepted specification, PR/commit, approval, artifact, exact
target, job and validation result. The issue shows a truthful summary and
blockers; optional Teams presents permitted summaries and links.

Completion of execution is not automatically functional acceptance. Missing or
ambiguous evidence is reported as unknown, not passed.

## Example: duplicate keys in a development Silver table

This is a fictional example, not a delivered template or access grant.

| Stage | What the team sees and decides |
| --- | --- |
| Request | An authorized engineer opens “Detect duplicate order keys before publishing the development Silver result.” The installed intake scope permits metadata analysis and specification drafting, not reading order records into the model. |
| Draft | The agent proposes a key-uniqueness check that fails publication on duplicates, preserves existing tables, and reports a private aggregate result. Deleting or deduplicating rows is explicitly out of scope. |
| Feedback | The business approver asks that a missing key also fail the check. The agent revises the specification and tests; the old draft is not the accepted scope. |
| Accept/build | The approver accepts the exact revised specification and bounded build together. The agent adds the check and focused tests, including duplicate, missing-key and valid synthetic fixtures. |
| PR | An independent human checks the implementation and test evidence, requests any in-scope corrections, and decides whether to merge. |
| Deploy | A separate approval names only the development workspace, exact artifact and bounded validation run. It does not authorize changing production, deleting historical data or scheduling recurring work. |
| Verify | Independent validation checks the exact Fabric job and expected aggregate outcome. Evidence stays private; the issue reports success, failure or a blocker with references. |

If publication fails, the failed check is evidence—not permission to repair
records, overwrite data or broaden access. The team decides the next bounded
change through the same process.

## Boundaries that make the process reusable

- **GitHub is the record, not chat.** Teams may support conversation, intake
  and navigation when explicitly integrated; stock Teams features are not
  approval or execution authority.
- **Private by default for solution work.** Specifications, configuration,
  mappings and detailed receipts remain private. Models have no default
  source-record access; metadata, synthetic data and permitted aggregates are
  deliberate input choices.
- **Runtime is a selected profile.** Native v1 uses Copilot Automations and
  Actions. Foundry/private Azure model hosting is optional, not a prerequisite;
  Entra, Fabric access and networking may still be necessary. Never silently
  switch provider on failure.
- **Limits have different scopes.** Bound each model task and control native
  credits, Actions, Fabric and other infrastructure spend separately. A credit
  limit is not an all-services invoice cap.
- **Failures do not widen authority.** Rejection stops affected work. Drift
  requires renewed applicable acceptance. An ambiguous job or unknown usage
  requires private reconciliation, not blind retry, zero-cost assumptions,
  automatic rollback or another identity.

See [human approval semantics](github-human-approval.md) for decision boundaries
and [day-2 usage](adopter-guide.md#day-2-run-and-change-the-solution) for the
operator's checklist.
