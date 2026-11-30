# Fabric Delivery OS

**Specification-first, human-governed, AI-assisted delivery for Microsoft Fabric.**

Fabric Delivery OS is a reusable delivery framework: it turns an authorized
person's request into a reviewed specification, a tested implementation, and a
separately approved Fabric deployment, with evidence linking every step.
It is not an operating system, a replacement for Fabric, a generic chatbot, or
a one-off demonstration.

> **Status:** The process below describes the intended product experience.
> This repository is in development and contains specifications, bounded source
> components and reference proofs—not a released end-to-end platform or
> one-command installer. The [GitHub-native v1 baseline](docs/github-native-v1.md)
> defines active delivery, independent reproducibility and later retirement gates.

## What it does

A team can use the same governance process for a Fabric incident or a planned
change: investigate within an allowed scope, agree the desired behavior before
building, review the implementation, then approve an exact deployment target.
Humans own decisions; agents produce proposals, code and evidence.

For example, an engineer reports duplicate order keys in a development Silver
table. The framework helps the team specify a duplicate-detection rule, build
and test the agreed change, review its PR, and deploy only the approved artifact
to the chosen development workspace. It does not infer permission to delete
existing rows, read source records into a model, or promote the change to production.

### The whole process

1. **Request.** An authorized human opens an issue in the private solution
   repository. Under installed policy, that exact request automatically starts
   bounded analysis and draft specifications—no extra initial approval click.
2. **Agree.** People comment, agents revise, and the business approver accepts
   the **exact current specification and its bounded build scope**. This is
   **one acceptance that also authorizes that build**, not a second build button.
3. **Build.** Agents implement and test within those bounds, then open a PR.
4. **Review.** An independent human reviews the implementation and decides
   whether to merge. Agents cannot self-approve or self-merge.
5. **Approve deployment.** An authorized human separately approves the exact
   artifact, target, effects and attempt. Merge alone is not deployment approval.
6. **Execute and verify.** A fixed worker uses its least-privilege Fabric identity
   to perform only approved effects. Independent validation and evidence return
   to the issue and, if configured, Teams.

An agent/App-created issue cannot authorize its own substantive work. Changed
scope or revision invalidates affected approvals. Rejection, drift, missing
rights, unknown usage or ambiguous effects stop the affected work, not the rules.

Read [how it works](docs/how-it-works.md) for the complete lifecycle and example,
or the [adopter guide](docs/adopter-guide.md) for people, prerequisites and setup.

## Repository and execution boundaries

| Component | Intended GitHub-native v1 role |
| --- | --- |
| GitHub | System of record for issues, specifications, decisions, PRs and evidence references |
| GitHub Copilot Automations | Bounded analysis, specification and implementation work using allowed native model access |
| GitHub Actions | Controlled orchestration, tests and separately approved fixed deployment |
| Microsoft Fabric | Data, processing, Lakehouses, semantic models and reports targeted by supported delivery modules |
| Microsoft Teams, optional | Conversational intake, feedback and navigation back to recorded GitHub decisions |

Foundry and private custom Azure model hosting are **not native-v1 prerequisites**.
Entra identities, Fabric permissions, networking or other Azure services may
still be needed for the chosen installation. Provider changes are explicit,
reviewed choices: unsupported access must not cause silent provider fallback.
Native credit limits are not a total-project budget or a cap on Fabric, Actions,
storage or other infrastructure charges.

The reusable framework is public and versioned. Each adopter keeps solution
specifications, code, configuration, target mappings and detailed evidence in
their **own private solution repository** and protected services. Adopters
reference a pinned framework release; they do not have to fork this repository
or maintain three personal repositories.

A separate adopter-owned public **Control** repository remains an option or
requirement where the actual GitHub plan and protection policy demand it.
Effective required-reviewer, secret, trusted-ref and bypass protections must be
verified in the repository where the protected job actually runs. **Calling a
public reusable workflow does not transfer public reviewer or secret protections
to a private caller.** Public Control must receive only opaque references and
allowlisted status, never private solution payloads. If that disclosure or those
protections are unsuitable, stop and choose a supported topology.

Teams is optional and nonblocking. A stock Teams integration does not by itself
grant approvals or execute this lifecycle. Licenses, accounts, MCP capabilities,
OAuth and IT consent depend on the selected integration.

## Setting up your own installation

Start with the [manual adopter checklist](docs/adopter-guide.md#day-1-prepare-an-installation).
There is no packaged repeatable bootstrap or complete installation wizard yet;
scripts come later. The checklist explains what to decide and verify, not
permission to activate today's source as a complete service.

Bring your own allowed GitHub/Copilot access, credits and spend controls,
designated approvers, supported protections, Fabric capacity/workspaces/data
contracts, and least-privilege workload identities. Keep solution-specific
configuration private rather than editing framework source.

A clean second installation with independent configuration and identities,
the same pinned release and no core source edits is a **release acceptance
requirement**, not proof already supplied here. Preserve existing repositories,
resources and data until delivery and independent reproducibility are accepted;
retirement then requires a separately approved exact plan.

## Human and agent process

The owner chooses scope and policy; the business approver accepts the current
specification/build; engineers review code and evidence; platform administrators
establish protected execution and Fabric identity boundaries. See
[who does what](docs/adopter-guide.md#who-does-what).

### Meet the delivery crew

Existing reference material uses the following display names for intended
specializations. They are not deployed services, identity grants, installed
skill bundles or a promise of eight concurrent agents.

![Fabric Delivery OS delivery crew with specification, architecture, build, review, deployment, observation and knowledge roles](docs/images/delivery-team.png)

*Concept artwork; the table below defines the documented personas.*

| Display name | Responsibility |
| --- | --- |
| Bob | Coordinate bounded work, dependencies and status |
| Wendy | Draft architecture, specifications and acceptance criteria |
| Scoop | Investigate allowed metadata and document unknowns |
| Muck | Propose data-engineering implementation |
| Lofty | Propose semantic-model and reporting changes |
| Dizzy | Test and independently validate results |
| Spud | Review implementation and risks; findings are not human approval |
| Roley | Prepare operational readiness and deployment proposals; not execution authority |

The [agent configuration guide](docs/agent-configuration.md) and
[offline role/skill resolver](docs/offline-role-skills.md) describe their bounded
reference contracts. Expertise and tools must be explicitly selected and pinned.
Names and prompts do not create an enforced sandbox.

## What exists today

The repository retains a bounded Python core, local authorization/spend/outbox
components, offline intake and rehearsal tools, fixed Fabric artifact compilers,
and optional direct-model/approval-verification components. Their individual
guides state what was actually tested and what remains unsupported.

Historical installed-package and local-kit proofs establish specific software
properties; they are not independent adopter installation or end-to-end release
acceptance. Separately scoped manual Fabric proofs do not establish native
issue-to-delivery governance, automatic promotion, or support for arbitrary new
pipeline templates. Passing tests and merged software do not activate a worker.

The earlier Foundry/private-host and supplemental WebAuthn routes remain
technical references, not default native-v1 onboarding. Current human decisions
use the configured person's explicit GitHub approval; no additional WebAuthn
ceremony or proof of their GitHub login method is required. See
[human approval semantics](docs/github-human-approval.md).

### Existing software and evidence reference

These links preserve the technical history without making it the default
quickstart. Read each guide's scope and limitations before using its interfaces.

| Area | References |
| --- | --- |
| Core and local operator | [Authorization](docs/authorization-core.md), [spend](docs/spend-guardrails.md), [offline operator](docs/offline-operator.md), [durable dispatch](docs/durable-dispatch.md) |
| Intake and coordination | [Request registry](docs/offline-request-registry.md), [offline GitHub intake](docs/offline-github-intake.md), [bounded issue observer](docs/bounded-issue-capture.md), [registry dispatch](docs/offline-registry-dispatch.md), [offline rehearsal](docs/offline-delivery-demo.md), [Teams intake](docs/offline-teams-intake.md) |
| Installation and verification | [Human-role contract](docs/installation-contract.md), [combined offline verification](docs/combined-offline-verification.md), [verification runner](docs/offline-release-runner.md), [ordinary runtime installation proof](docs/ordinary-runtime-installation-proof.md), [private offline kit scope](docs/offline-patched-host-kit.md) |
| GitHub native evidence | [Native approval observer](docs/native-approval-verifier.md), [OIDC verifier](docs/github-oidc-verifier.md), [approval broker](docs/native-approval-broker.md), [control run linkage](docs/control-run-link.md), [fixed HTTP transport](docs/fixed-control-http-transport.md) |
| Optional direct-model profile | [Bounded SDK runtime](docs/bounded-agent-runtime.md), [private agent host](docs/private-agent-host.md) |
| Retained optional/legacy setup | [Manual two-App, public-Control and Azure preparation procedures](docs/legacy-manual-setup.md)—historical reference, not native-v1 prerequisites or a shipped installer |
| Optional supplemental approval history | [External verifier](docs/external-approval-authority.md), [consent state](docs/external-approval-state.md), [fresh scope](docs/fresh-scope-verification.md), [enrollment proof](docs/enrollment-proof-verification.md), [browser codec](docs/enrollment-browser-codec.md), [ceremony state](docs/coherent-ceremony-state.md), [transport integration](docs/enrollment-transport-integration.md) |
| Protected input and identity primitives | [Operator token verification](docs/operator-access-verification.md), [Entra public keys](docs/fixed-entra-signing-keys.md), [private input objects](docs/private-input-objects.md), [stored scope/input binding](docs/stored-scope-input.md) |
| Bounded Fabric work and historical proofs | [SQL-to-Bronze module](docs/sql-bronze-module.md), [Bronze-to-Silver module](docs/bounded-bronze-silver.md), [Dev bootstrap](docs/fabric-dev-bootstrap.md), [manual Dev pilot scope](docs/manual-owner-local-dev-pilot.md), [live-operation boundaries](docs/live-operations.md) |

Earlier public native gate smoke tests recorded human approval, rejection and
refusal of a representative Actions-bot token. The
[bounded bot-refusal run](https://github.com/Remc0000/Fabric-Delivery-OS-Control/actions/runs/44172361707)
and [evidence/cleanup PR](https://github.com/Remc0000/Fabric-Delivery-OS-Control/pull/7)
are historical evidence, not an adopter service or proof for every App identity.
The [software integration PR](https://github.com/Remc0000/Fabric-Delivery-OS/pull/41)
likewise records a bounded integration, not live release acceptance.

## Contract reference

Start with the [active GitHub-native baseline](docs/github-native-v1.md).
The broader [OpenSpec design](openspec/changes/establish-fabric-delivery-os/design.md)
and [implementation checklist](openspec/changes/establish-fabric-delivery-os/tasks.md)
retain scoped history and remaining work; checkbox counts are not readiness scores.

- [GitHub lifecycle and revision-linked feedback](openspec/changes/establish-fabric-delivery-os/specs/github-lifecycle/spec.md)
- [Human authorization and single-use requests](openspec/changes/establish-fabric-delivery-os/specs/human-authorization/spec.md)
- [Onboarding and workspace choices](openspec/changes/establish-fabric-delivery-os/specs/onboarding/spec.md)
- [Distribution and reviewed upgrades](openspec/changes/establish-fabric-delivery-os/specs/distribution/spec.md)
- [Agent isolation and fixed deployment](openspec/changes/establish-fabric-delivery-os/specs/agent-execution/spec.md)
- [Information boundaries](openspec/changes/establish-fabric-delivery-os/specs/information-boundaries/spec.md)
- [Skills and tools](openspec/changes/establish-fabric-delivery-os/specs/skills-and-tools/spec.md)
- [Spend guardrails](openspec/changes/establish-fabric-delivery-os/specs/spend-guardrails/spec.md)
- [Optional Teams experience proposal](openspec/changes/add-teams-experience-layer/proposal.md), [design](openspec/changes/add-teams-experience-layer/design.md), [contract](openspec/changes/add-teams-experience-layer/specs/teams-experience/spec.md) and [checklist](openspec/changes/add-teams-experience-layer/tasks.md)
- [Historical direct-model proposal](openspec/changes/build-bounded-foundry-agent-runtime/proposal.md), [design](openspec/changes/build-bounded-foundry-agent-runtime/design.md), [contract](openspec/changes/build-bounded-foundry-agent-runtime/specs/bounded-agent-runtime/spec.md) and [checklist](openspec/changes/build-bounded-foundry-agent-runtime/tasks.md)

Specifications describe behavior and constraints. Structural validation, source
review and historical software acceptance do not substitute for the applicable
human decision, effective installed protection or independent delivery evidence.
