# GitHub-native v1: deliver, reproduce, then retire

## Selected direction

The owner selected GitHub-native delivery and, on 2026-11-30, confirmed this
order: first deliver the working solution and make installation reproducible;
only afterward assess whether Azure resources or repositories can be removed.
This is the current delivery baseline, not a released installer or a live result.

The intended path is:

1. An authenticated authorized-human issue starts bounded analysis and draft specs.
2. Feedback produces a linked revision until the current specification is accepted.
3. That acceptance also authorizes its exact bounded build, without another build click.
4. Agents implement/test and propose a PR; a human reviews and merges it.
5. Each exact-target deployment requires its own applicable human approval.
6. Fixed deployment workers and independent validation produce private evidence.

An agent/App-created issue cannot authorize its own substantive work. Changed
scope or revision invalidates affected approvals. Model output, passing tests,
task completion and a merged source change are not deployment approval.

## Runtime and repository roles

| Component | GitHub-native v1 responsibility |
| --- | --- |
| GitHub Copilot Automations | Bounded analysis, specifications and code generation using configured native model access and credits |
| GitHub Actions | Trusted orchestration, tests and separately approved deterministic deployment |
| Microsoft Fabric | Data processing, storage, semantic models and reports |
| Entra/workload identities | Least-privilege Fabric access where required, separate from model/approval identities |
| Foundry/private Azure agent host | Optional separately selected profile, not a GitHub-native prerequisite |

This does not mean every Azure dependency is unnecessary. Authentication,
networking, private connectivity or a selected control profile may still need
Azure services. GitHub-hosted processing must satisfy the adopter's data policy;
it is not equivalent to private-tenant model hosting. Unsupported access or
isolation stops the affected operation rather than changing provider silently.
Selected tools and prompts are not proof of a structural sandbox.

The target default is a public versioned framework plus an adopter-owned private
solution repository. An adopter references a pinned framework release; it need
not maintain another framework fork. Generic implementation belongs in the
framework; solution specs, configuration, artifacts and detailed evidence stay
private. Moving pilot code into shared distribution remains implementation work.

A separate public control repository remains available where the selected
native approval policy requires it. On GitHub Free, required-reviewer jobs must
run in the actual public control repository. Importing its workflow into a
private caller does not transfer protections. Do not promise a two-repository
installation until the actual plan, effective private protections, reviewer/
bot/ref/bypass behavior and intended metadata disclosure are verified. Preserve
the current control repository until a replacement is proved and retirement is
separately approved.

## Reproducible installation is part of delivery

The supported installation must provide:

- A version-pinned framework/template and one documented installation
  configuration, without hard-coded author accounts, repository IDs or machine paths.
- Guided least-privilege setup, documented manual owner/administrator actions,
  protected credential handling and explicit pause/recovery behavior.
- Profile-specific preflight for supported platforms/tools, GitHub feature and
  licensing availability, native model/credit controls, human roles, secret/ref
  boundaries, Fabric capacity/workspace access and required workload identities.
- Honest ready, missing, incompatible, unauthorized, unknown and not-applicable
  states; no Foundry quota/endpoint check blocking a GitHub-native-only profile.
- A clean installation rehearsal using another private project, independent
  configuration and identities, and the same pinned release without core edits
  or access to the original installation's credentials, local kits or secrets.

Synthetic/template checks and a second directory on the original workstation
are useful partial evidence, not proof of independent adopter installation.
Supported platforms and remaining manual steps must be explicit; no untested
cross-platform or zero-click claim. Initialization/status tooling is a delivery
requirement, not an already shipped command.

The bounded first release still needs the selected source-to-Lakehouse-to-
semantic-model/report outcome and genuine issue/spec/build/PR/validation proof.
Teams remains optional and does not delay this path. No new marketplace,
always-on custom agent host or additional workload is required for v1.

## Retirement gate

Existing resources, repositories, credentials, data and historical evidence are
preserved while delivery and reproducibility are unfinished. Mark an old path
optional/deferred; do not treat it as permission to delete or archive it.

Only after accepted delivery and reproducibility evidence may an operator
propose retirement. The separate proposal must enumerate exact resources/repos,
remaining references and dependencies, state/data/evidence retention, rollback
or recovery constraints, cost/risk impact and intended effects. An authorized
human must approve that exact plan before deletion, archival or revocation.
An apparently idle resource, absence of Foundry calls, a date target, budget
window or use of fewer repos in a new template is not retirement authority.

Preservation does not waive existing spending limits, mandatory shutdown or
approved pause policies. Continue those policies and stop unadmitted paid work;
do not infer indefinite powered-on operation or destructive cleanup.
Routine short-lived token expiry/revocation and incident response keep their
own approved security policies; this gate concerns retirement, not suspension
of necessary credential hygiene.

## What this baseline does not prove

This decision changes active scope and future acceptance criteria, not frozen
SDK/store contracts, historical proof claims or live authority. Existing
Foundry, control and optional WebAuthn software keeps its scoped semantics.
Native task acceptance is not execution proof; execution is not validated PR/CI
or Fabric delivery. Effective native protections, budgets, fresh bounded live
admission and each deployment still require their own applicable evidence.
