# Adopter guide

Use Fabric Delivery OS as a shared, versioned delivery framework around your own
private Fabric solution. You bring the business scope, accounts, protections,
identities and targets; the framework supplies reusable contracts and, as they
are released, supported delivery assets.

> **Preparation, not a shipped installer:** This guide describes the intended
> adoption experience and a manual conceptual checklist. Complete configuration
> schemas, setup scripts and packaged repeatable bootstrap come later.
> Existing source/reference proofs do not establish a released end-to-end
> installation. Check the [active v1 baseline](github-native-v1.md) before activation.

## What you adopt and what you own

| Location | Belongs here |
| --- | --- |
| Public framework | Generic specifications, supported reusable assets, synthetic examples, versioned releases and technical documentation |
| Your private solution repository | Business issues, solution OpenSpec changes, implementation, tests, non-secret installation configuration, chosen target mappings and private evidence references |
| Your approved protected services | Credentials, workload identity configuration and evidence too sensitive or large for the repository |
| Optional adopter-owned Control repository | Trusted protected-job definitions and opaque references/allowlisted status where your GitHub plan requires this topology |

Reference a reviewed, pinned framework release instead of copying and editing
core source for each project. You need not fork the framework or create three
personal repositories. Availability of a suitable release is an acceptance
gate; this instruction does not imply one has already shipped.

A public Control repository may still be necessary for your selected GitHub
plan/protection policy. Required-reviewer and secret protections must be
effective where the protected job runs. A public reusable workflow **does not**
transfer its public protection features to a private caller. Verify plan
support, reviewers, bot exclusions, trusted refs, secret release and bypass
behavior in the actual installation. If public operational metadata disclosure
is unacceptable, do not use that topology or weaken its gates.

Keep actual account/repository identities, workspace/item mappings, data
contracts, policy choices and evidence private. Credentials never belong in
Git, issues, prompts or public Actions logs. Protect private configuration
changes through review; a configuration assertion is not identity proof.

## Who does what

| Role | Responsibility |
| --- | --- |
| Solution owner | Owns scope, policy, budget, role assignments, support expectations and final delivery/reproducibility acceptance |
| Business approver | Reviews feedback and accepts the exact current specification together with its bounded build |
| Engineer / implementation reviewer | Supplies contracts and tests, reviews proposed changes, independently decides PR merge and investigates failures |
| Platform administrator | Verifies GitHub protections, allowed Copilot access, Fabric capacity/workspaces, least-privilege identities, networking and protected credential handling |
| Deployment approver | Authorizes the exact artifact, target, permitted effects and execution attempt separately from specification acceptance and merge |
| Independent validator | Checks actual execution/output evidence against acceptance criteria and reports unresolved limitations |
| Agents and fixed workers | Agents propose/analyze/build/test; fixed workers execute admitted supported effects. Neither supplies human approval |

People may hold multiple roles only where installed policy explicitly permits
it, without collapsing distinct decisions or required independence. Document
who reviews whom, separation requirements and absence/revocation procedures.
Agent names, App registration and a user's login are not role authorization.

## Before you start

- **GitHub/Copilot:** Allowed accounts/organization access and Copilot Automations
  availability for the intended repositories, approved model/data policy,
  credits and spend controls, Actions availability and designated human approvers.
- **Effective protection:** A supported plan and verified review, trusted-ref,
  environment/secret and bypass controls for your chosen topology. Do not rely
  on features merely because their names appear in a workflow.
- **Fabric:** An allowed capacity, chosen workspaces, data contracts and explicit
  mappings for each environment you actually intend to use. No implicit trial,
  auto-selected capacity or assumed test/production mapping.
- **Identity/network:** Least-privilege workload identities and required
  Entra/Fabric consent, rights and connectivity. Separate model, orchestration,
  human approval and deployment authority. No model-held credentials or
  default source-record access.
- **Cost/operations:** An accountable owner, bounded task limits, service-specific
  spend controls, monitoring, stop/pause behavior and failure reconciliation.
  Native credits do not cover or cap every infrastructure bill.
- **Optional Teams:** Verify the specific integration's licenses, accounts,
  supported capabilities/MCP, OAuth and IT consent. Teams is not a prerequisite
  and must not block the GitHub path.

Native v1 does not require Foundry access or a custom private Azure model host.
Those are separately selected optional profiles, not fallback when native
access is unavailable. Azure/Entra dependencies for identity or networking may
still apply.

## Day 1: prepare an installation

These are manual decisions and verification steps, not invented commands or a
configuration schema. Before any resource, permission or paid execution change,
obtain the applicable exact setup/deployment authorization.

1. **Choose a bounded first outcome.** For example, a development-only
   source-to-Lakehouse change with a defined semantic-model/report outcome.
   Record acceptance criteria, non-goals, supported modules and prohibited
   effects. Do not assume the framework already implements every requested
   pipeline or production promotion.
2. **Select the baseline and pin.** Review the active native-v1 baseline and
   available framework assets. Record the intended immutable release/ref,
   supported platform and all known missing integration. Stop short of
   activation if a required release capability is not supplied.
3. **Prepare the private solution repository.** Place business issues and
   solution specifications there; use its OpenSpec changes for proposal/design,
   behavior contracts and acceptance tasks. Keep solution implementation and
   tests alongside them. Generic reusable improvements belong in framework PRs,
   not embedded private mappings in public defaults.
4. **Record private installation decisions.** Identify allowed repositories,
   people and roles, intake policy, model/input/tool limits, framework pins,
   data contracts, capacity/workspace targets, identity references, protection
   policy and evidence retention. These are configuration topics, not a
   claim of a completed universal schema. Store secrets separately.
5. **Verify the GitHub execution boundary.** Establish supported human review,
   secret release, trusted-ref and bypass protections in the actual job
   repository. If Control is required, review its public metadata disclosure
   and limit it to opaque references and allowlisted status. Test rejection
   and bot refusal as well as a positive human decision.
6. **Verify Fabric and identity boundaries.** The platform administrator checks
   exact capacity/workspace mappings, data permissions and network reachability
   under the intended identities. Request only rights justified by the selected
   operations. A working owner login does not prove a workload identity works.
7. **Establish bounded intake and decisions.** Verify that an authorized-human
   issue starts only bounded analysis/spec drafting, that agent/App issues wait
   for human scope, and that exact specification acceptance authorizes only its
   bounded build. Separately verify PR review/merge and exact-target deployment
   approval. Never let a model manufacture these decisions.
8. **Rehearse safely, then verify the approved outcome.** Begin with synthetic
   tests and negative cases. A separately authorized live rehearsal must produce
   actual issue/spec/build/PR, deployment and independent validation evidence.
   Record missing, incompatible, unauthorized and unknown states truthfully.
   A local preflight or synthetic pass is not live readiness.
9. **Prove reuse before accepting a release.** Reproduce the supported outcome
   in another private project using independent configuration and identities,
   the same pinned release and no core source edits or original credentials.
   An additional directory or kit installation alone does not establish this.
   Capture remaining manual steps and obtain independent acceptance.

## Day 2: run and change the solution

| Situation | What to do |
| --- | --- |
| New incident or change | An authorized human files a private issue with desired behavior, scope and constraints. Installed policy starts bounded analysis and draft specs automatically. |
| Feedback on a draft | Comment on the linked current revision. Agents revise; continue until its exact behavior and bounded build can be accepted together. |
| Ready to implement | Record one acceptance of the exact current spec and bounded build. Do not add a separate build click, infer acceptance from silence, or reuse an earlier revision's decision. |
| PR is ready | An independent human reviews actual changes and checks before deciding merge. Agents may fix in-scope findings but cannot approve or merge themselves. |
| Ready to deploy | Review and separately approve the exact artifact, target/baseline, effects, identity, limits, validation and attempt. A merge is not deployment approval. |
| Draft, PR or deployment rejected | Record the reason and pause affected work. Revise within allowed scope or request renewed acceptance; do not route around the reviewer. |
| Scope, spec, artifact or target drifts | Invalidate affected approvals and return to the applicable decision. An unchanged unrelated approval is not permission for changed work. |
| Model, test or protection fails | Publish a truthful blocker privately. Do not change provider, widen permissions, remove checks or treat unavailable checks as passed. |
| Fabric effect or usage is ambiguous | Preserve intent, receipts and data; reconcile the exact job/effect/usage privately before proposing a new attempt. Do not blind-retry, assume zero usage, overwrite or roll back automatically. |
| Verified result | Link independent validation and remaining limitations to the issue; share only permitted summaries through optional Teams. Functional acceptance is not permission for another deployment. |
| Framework upgrade | Propose a separate reviewed pin/configuration change, verify compatibility and protections, and repeat affected evidence. Skill updates do not upgrade framework code or permissions. |
| Retire old infrastructure | Wait for accepted delivery and independent reproducibility, then obtain a separate approval naming exact resources/repos, dependencies, retention and recovery constraints. |

Existing repositories, resources, credentials and data remain preserved until
that retirement gate. Preservation does not override mandatory shutdown, pause
or spending policies; it is not permission to keep unapproved paid work running.

See [how it works](how-it-works.md) for the end-to-end example,
[human approval semantics](github-human-approval.md) for decision bindings and
[the README technical index](../README.md#existing-software-and-evidence-reference)
for the bounded tools and historical evidence already present.
