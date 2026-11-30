# Fabric-Delivery-OS

Specification-first, human-governed delivery for Microsoft Fabric.

The intended workflow takes a private solution issue through discovery,
specification, implementation, and staged delivery. Agents do bounded work;
humans decide what may be built, merged, and deployed.

## What exists today

**There is no complete runnable platform or released installer.** Cloning this
repository does not start agents, configure approvals, or provision resources.

### Reviewed software versus integration

On 2026-11-30 the human reviewed and merged PR #29 through #40 into their
predecessor branches. Human merge of [PR #41](https://github.com/Remc0000/Fabric-Delivery-OS/pull/41)
integrated #29 through #36 into `main`. This successor integration adds the
already accepted #37 through #40 changes while preserving that acceptance
documentation. Its source/dependencies/tests/scripts remain byte-matched to
the retained 612-case installed CP314 proof. The current kit retains its
separate actual installation proof; neither is another suite run or live
acceptance.

Review and merge this successor integration PR targeting `main` to complete
the software integration. Do not merge into an obsolete predecessor branch
and assume the change reached `main`. Check the actual base and diff before
each human merge. Historical "in review" labels and pending-human statements
below describe earlier evidence snapshots; current bounded acceptance is in the
[OpenSpec checklist](openspec/changes/establish-fabric-delivery-os/tasks.md).

The [OpenSpec task checklist](openspec/changes/establish-fabric-delivery-os/tasks.md)
separates completed bounded components from unfinished live integration and
labels work still in review. Its raw checkbox percentage is not an end-to-end
readiness score; only separately recorded human acceptance completes a release.

The author's pilot now has separate permission for Azure deployment/use and
live Fabric processing. [Live operation and restart guidance](docs/live-operations.md)
keeps that permission distinct from verified readiness, native grants and
the deployment/security gates. No Azure host or live Silver result is claimed
by recording permission.

| Area | Actual status |
| --- | --- |
| Framework in this revision | One usable Python package: immutable manifests, local single-use authorization, local spend reservations, a [transactional local outbox](docs/durable-dispatch.md), read-only native approval evidence, cryptographic GitHub OIDC verification, and an [offline operator entry point](docs/offline-operator.md). Human review and installation acceptance remain separate requirements. |
| Authorization and identity boundary | Native/OIDC observations cannot become execution grants. Private request/input binding, actual App provenance, bypass policy, human credential provenance, and live installation proof are unresolved. The local authorization store accepts only externally verified bindings from a trusted adapter, not agent assertions. |
| Offline request/policy admission | A [dedicated local registry](docs/offline-request-registry.md) binds immutable policies, private issue revisions and manifests, retaining proposed/revoked/invalidated state. It authenticates no inputs/humans and cannot issue grants; live adapter/provenance integration remains missing. |
| Offline issue intake continuation | The [bounded GitHub capture adapter](docs/offline-github-intake.md) normalizes explicitly supplied private snapshots into proposed discover requests. It does not fetch issues or authorize discovery. [Teams intake contracts](openspec/changes/specify-offline-teams-intake/proposal.md) remain specification-only; no Teams connector is supplied. |
| Private issue observation in review | A [separate optional GET-only observer](docs/bounded-issue-capture.md) reuses the existing fixed-origin client, checks exact private bindings and four-read drift/window/size limits, and returns private normalized data plus an inert receipt. Fourteen focused cases and the exact `0e04dd3` full 567-case installed suite passed. No live fetching, authenticated first-human scope, registry admission, grant or agent activation is claimed. |
| Offline registry-bound coordination | A [separate four-file coordinator](docs/offline-registry-dispatch.md) joins proposal revalidation with existing grant consumption/reservation and rechecks before one claim. Its version-2 outbox rejects legacy access; proposal consistency is not human-approved issue provenance or live activation. |
| Offline role/skill selection | A [pure local resolver and runnable synthetic example](docs/offline-role-skills.md) support manually edited role policy/profile JSON, compatible supplied candidates, exact pins, visible quarantine and explicit LKG snapshots. It downloads/executes nothing; real role expertise, loaders and hosted agents remain unfinished. |
| Declared installation human roles | A [typed role contract and validator](docs/installation-contract.md), accepted through [PR #27](https://github.com/Remc0000/Fabric-Delivery-OS/pull/27), checks complete declared human assignments, explicit solo sharing and configured separation pairs. It authenticates no humans and grants no authority; full installation and live acceptance remain separate. |
| Complete offline rehearsal | [`demo-delivery`](docs/offline-delivery-demo.md) exercises synthetic issue/skills/proposal/test-grant/one-claim/result plus durable drift refusal in fresh temporary stores. It is not live agent implementation, authenticated human approval or Fabric deployment. |
| Bounded model runtime continuation | [Direct-model Python SDK runtime and offline runtime preflight](docs/bounded-agent-runtime.md), accepted by the owner's squash merge of [PR #24](https://github.com/Remc0000/Fabric-Delivery-OS/pull/24). That revision passed 347 source and 110 installed-package cases without skips. Live host/IAM/authentication/cancellation remain unproven; the merge activated no agent. |
| Bounded Dev bootstrap | [Two owner-local Dev resources were created and read back](docs/fabric-dev-bootstrap.md) under separate human approval: an explicitly capacity-assigned workspace and schema-enabled Lakehouse. This original metadata-only proof is not agent hosting, SQL load proof, a shared installation or delivery acceptance; later manual-pilot evidence has a separate scope. |
| Native GitHub gate proof | Separate public control smoke tests demonstrated human approval, human rejection, and refusal of a representative Actions-bot token. These are bounded gate tests, not production authorization or worker/cloud integration. |
| Azure runtime and onboarding | No complete cloud installer, complete cloud preflight, active worker, real model call, or native-governed live Fabric integration is supplied. The separate manual Dev pilot does not establish these prerequisites. |
| Private Azure agent host continuation | [One-shot analysis host and reusable onboarding](docs/private-agent-host.md), accepted through [PR #25](https://github.com/Remc0000/Fabric-Delivery-OS/pull/25). Existing trusted ready work only; no request/grant creation, Fabric Apps, Foundry Hosted Agent, public listener or automatic deployment. Model output remains a private proposal requiring later human approval. Cloud installation and real model authentication remain separately gated. |
| Native approval broker continuation | [Private registration, evidence correlation and external-grant handoff](docs/native-approval-broker.md) are accepted through the owner's squash merge of [PR #26](https://github.com/Remc0000/Fabric-Delivery-OS/pull/26). Native/OIDC observations still cannot issue grants. Only an already externally authorized grant can enter the existing coordinator; authentication and live activation remain separately gated. |
| External approval verification in review | An [isolated optional schema/cryptographic verifier](docs/external-approval-authority.md) supplies read-only evidence for the selected native GitHub AND WebAuthn route. Independent static security review found no high-confidence vulnerabilities; human review, authentic enrollment, trusted context, durable replay and importer integration remain separate prerequisites. It issues no grants. |
| Control run linkage in review | A [separate offline once-attempt run-link unit](docs/control-run-link.md) checks synthetic dispatch responses and exact returned-run bindings without retry or run adoption. Its new [optional fixed control HTTP transport](docs/fixed-control-http-transport.md) passed ten focused cases and exact `963097a` full 577-case installed CP314 proof; independent static review found no high-confidence vulnerabilities. It is privileged/stateless, not authenticated admission or live App provenance. Receipts remain execution-disabled, human review is pending, and no broker or worker is activated. |
| Durable consent state in review | A [separate optional consent-state unit](docs/external-approval-state.md) persists fresh challenges and re-verifies signed evidence during local consumption, with atomic counter/replay state and conservative storage quarantine. Nine focused cases passed; independent static security review and schema-fix confirmation found no high-confidence vulnerabilities. Human review, fresh scope consumption, authentic ingress, issuer/importer and live authority remain unsupported or separately gated. |
| Fresh scope verification in review | A [separate fresh-scope API](docs/fresh-scope-verification.md) verifies signed scope evidence against the locked pre-counter without changing historical counter semantics. Expiry and exact Chromium client-data compatibility checks are covered; independent static review found no high-confidence vulnerabilities. Durable scope consumption and authentic context remain separate. |
| Enrollment proof in review | A [read-only creation plus signed-confirmation verifier](docs/enrollment-proof-verification.md) checks key possession and the actual signed confirmation counter, not hardware custody or authenticated enrollment. [Browser transport helpers](docs/enrollment-browser-codec.md) preserve opaque signed bytes. Initial state, authentic identity/root custody and live ceremony acceptance remain unproved. |
| Coherent local ceremony state in review | A [separate schema-2 store](docs/coherent-ceremony-state.md) persists fresh enrollment/scope nonces and actual candidate signatures, consumes full run-linked scope under its locked pre-count, and requires that exact spent predecessor for consent using one counter. Thirty focused synthetic state/legacy/import/real-transport cases passed. Root custody, authenticated ingress, issuer/importer, human review and live acceptance remain separate. |
| Delegated operator-token primitive in review | A [separate read-only Entra v2 verifier](docs/operator-access-verification.md) checks actual pinned RSA signatures, exact custom-API/tenant/browser/immutable subject and purpose-specific delegated scopes under conservative current limits. Eight focused synthetic cases passed. No live pins/app registration, browser session, GitHub mapping, service, grant conversion or human acceptance is supplied. |
| Entra public key acquisition in review | A [separate fixed commercial-tenant v2 metadata/key observer](docs/fixed-entra-signing-keys.md) supplies public RSA pins for the unchanged delegated verifier. Ten new and eight unchanged focused cases, clean static review and exact `d31adcb` full 587-case installed CP314 proof passed. Exact URLs/no ambient auth/redirect/retry and Date/Age expiry apply. No live key fetch, accepted policy, operator admission or grant is claimed. |
| Immutable private input objects in review | A [separate guarded input-only store](docs/private-input-objects.md) freezes bounded exact UTF-8 BLOBs/references using reviewed local state machinery, permanent request uniqueness and exact retained store/file/successful-snapshot pins. Fifteen focused cases, initial/narrow static reviews and exact `65c1570` full 602-case installed CP314 proof passed. It authenticates no upload/scope and signs no seal. Readable bytes do not reconcile uncertainty; two-file guard/power-loss, private-host and genuine human/live gates remain separate. |
| Signed scope/storage join in review | A [separate read-only stored-scope reader](docs/stored-scope-input.md) reuses existing historical verification and binds the exact verified seal storage UUID/request/digest/size/window to the actual private object, with post-verification re-read and conservative clock/snapshot checks. Ten focused real synthetic signature cases, clean static review and exact `e68a537` full 612-case installed CP314 proof passed. It returns private bytes plus inert evidence, not fresh consumption, an issuer, grant or worker activation. |
| Combined offline verification | Exact unaccepted code commit `7b8b720` passed [548 installed cases across all 37 test modules](docs/combined-offline-verification.md), with runtime and authority dependencies present and zero failures/errors/skips. All 42 packaged Python files matched; source-boundary children and checkout script/Node assets remain distinct. This is not live deployment, released installation or full OS acceptance. |
| Reusable offline verification in review | A [repository-owned verification runner](docs/offline-release-runner.md) requires exact frozen/installed/wheel inputs and real fixtures, refuses hash/RECORD/path/evidence drift, and retains complete offline logs. Its exact frozen `93cfe9a` run passed all 553 cases across 38 modules with zero failures/errors/skips; actual evidence-adoption refusal preserved prior bytes/times. It downloads/installs nothing itself, activates no service and is not a release or isolation decision. |
| Patched ordinary installation proof in review | [Actual PSF standard CPython 3.14.10/ordinary venv INSTALL](docs/ordinary-runtime-installation-proof.md), separate from embeddable staging, passed the exact `0e04dd3` full 567-case suite. Default START exited 3/live-blocked with unchanged empty synthetic stores. [Preserved private offline kits](docs/offline-patched-host-kit.md), now including the current `e68a537` candidate, passed distinct fresh kit-only byte/metadata installations; the latest matches 52 Python files/12 packages/57 RECORD entries and the separately tested 612-case environment. No additional suite run, Azure host, native authority, public release or live acceptance is inferred. |
| Bounded Dev Silver continuation | [Offline Bronze-to-Silver compiler and fixed workers](docs/bounded-bronze-silver.md), accepted through [PR #24](https://github.com/Remc0000/Fabric-Delivery-OS/pull/24). Preserves all supplied columns and supplies frozen bootstrap/validation artifacts. Live Silver discovery, schema creation, deployment and execution still require separate authorization and proof. |
| Manual Dev baseline | One separately permitted read-only notebook completed and its exact job-bound exit value was independently checked. All ten declared pinned Bronze table checks passed; Silver remained absent. This is point-in-time declared-baseline evidence, not original SQL fidelity, Silver delivery or native agent execution. |
| First Fabric module | [SQL-to-Bronze compiler](docs/sql-bronze-module.md): three frozen stages (version 1) or a Dev-only release (version 2), with a fixed bounded create-only Spark worker. The [manual Dev pilot](docs/manual-owner-local-dev-pilot.md) completed load and target-only validation in supplied verified evidence; hosted governance, Test/Prod and independent source-count fidelity remain unproven. |

The [bot-refusal proof run](https://github.com/Remc0000/Fabric-Delivery-OS-Control/actions/runs/44172361707)
used workflow revision `3c8ab11dfb2660dd451d701e11458527c67bc868`.
The token could read the run but was not an eligible reviewer; its review attempt
returned HTTP 422 with no reviewable request. The native gate remained waiting,
with no runner or steps started and no review history. The run was cancelled
without approval, the workflow disabled, and the temporary environment removed.
This tests that Actions token only, not every future GitHub App identity. The
author's control repository is proof evidence, not a shared service for adopters.
The [control evidence/removal PR #7](https://github.com/Remc0000/Fabric-Delivery-OS-Control/pull/7)
records the scope and cleanup; it is not framework integration acceptance.

## Repository and execution boundaries

**Current human approval choice (2026-11-30):** explicit approval through the
configured GitHub account is sufficient for the human decision; there is no
additional WebAuthn, YubiKey or passkey-enrollment requirement.
An authorized human's issue SHALL automatically start bounded analysis and draft
specifications under configured project policy; building and deployment retain
their later explicit approvals. This is the intended flow, not current live intake.
[Approval semantics and remaining implementation boundaries](docs/github-human-approval.md)
distinguish this choice from a running issuer, workload identity or Fabric rights.

| Repository | Visibility | Responsibility |
| --- | --- | --- |
| Framework (this repository) | Public | Reusable Python primitives, offline checks, specifications and proposed runtime/module contracts; future versioned framework releases |
| Installation control (adopter-owned) | Public | Trusted native GitHub approval gates for that installation |
| Solution (adopter-owned) | Private | Issues, solution specifications, implementation, configuration, and detailed delivery evidence |

GitHub Free supports native required-reviewer gates in the public control
repository. **Protected jobs must run in that control repository itself.**
Calling a public reusable workflow from a private solution workflow does not
transfer the protection. Each adopter must verify reviewer eligibility,
trusted workflow/ref restrictions, and prevention of administrative bypass
before activation.

Public workflow definitions, run existence, timing, stage labels, and actor
information exposed by GitHub can be visible. Public control must receive only
opaque request references and allowlisted status, never private mappings,
manifests, code, prompts, records, model output, or raw logs. If that operational
metadata disclosure is unacceptable, this GitHub Free topology is incompatible;
do not activate it or weaken its gates.

In the planned architecture, autonomous model work runs on **private,
adopter-owned Azure compute using approved Foundry model deployments**, initially
with Python and Microsoft Agent Framework. The minimal trusted public dispatcher
is not where models or private code execute. Fixed, deterministic, isolated
deployment workers use separate environment identities; they do not let an agent
or arbitrary generated script wield deployment credentials. Azure hosting alone
does not guarantee that downstream tools/model routes meet a tenant or regional
data policy.

## Human and agent process

### Meet the delivery crew

The crew uses **Bob the Builder-inspired display names** to make its work easy
to follow. These are documented target responsibilities, **not eight deployed
agents or new authenticated identities**. Today the repository supplies bounded
offline components and role/skill selection; it does not provision this crew.

| Name | Job | Intended skills and expertise | Delivers |
| --- | --- | --- | --- |
| **Bob** | Delivery coordinator | Request decomposition, dependency planning, OpenSpec traceability, bounded parallel work | A work plan, clear handoffs and honest progress/blocker reports |
| **Wendy** | Solution architect and specification lead | Fabric architecture, medallion design, OpenSpec, acceptance criteria | A proposed specification and impact analysis for human review |
| **Scoop** | Metadata investigator | OneLake catalog, SQL database/warehouse metadata, dependency discovery, Microsoft Learn grounding | Scoped structural findings and explicit unknowns, not source records in model context |
| **Muck** | Data engineering builder | Spark notebooks, Lakehouse/Delta, pipelines, SQL-to-Bronze and Bronze-to-Silver contracts | Implementation changes and a private review PR; never a self-approved deployment |
| **Lofty** | Semantic model and reporting builder | Semantic-model authoring, DAX, Direct Lake and Power BI report authoring | Proposed models, measures and reports grounded in approved business definitions |
| **Dizzy** | Quality and validation specialist | Focused tests, schema/key checks, reconciliation, failure and drift cases | Test evidence and reproducible failures; worker completion alone is not acceptance |
| **Spud** | Independent implementation and risk reviewer | Code/security review, least privilege, data-policy and contract checks | Findings and change recommendations, never human approval or an execution grant |
| **Roley** | Operations and delivery preparation specialist | Fabric administration, Azure planning, monitoring, cost and recovery checks | Readiness evidence and an exact delivery proposal; approved deployment stays with fixed workers |

These are specializations of the existing discovery/specification, build and
review profiles, with coordination and operational preparation alongside them.
They are not new runtime `role_id` values, installed skill bundles, model
deployments or tool permissions. The listed expertise must still be configured,
reviewed and pinned through the
[role/skill policy and immutable snapshot mechanism](docs/offline-role-skills.md).
An available assistant skill is not automatically an installed OS capability.

**Want to tune an agent?** [Edit its instructions and selected skills](docs/agent-configuration.md)
using text/JSON files, with an editable Wendy example and explicit current limits.

**Names are not security identities.** Requests and evidence must retain their
configured role/profile and immutable bindings; changing a nickname grants no
rights and cannot change a reviewed run. Builders do not approve their own
changes. Spud and Dizzy provide evidence, not human acceptance. Roley may prepare
delivery, but only separately approved, fixed deterministic workers may perform
it under the environment's own identity.

This is the **target lifecycle**, not an already wired end-to-end workflow.

```mermaid
flowchart TD
    I["Human: describe intent in a private solution issue"]
    AI["Agent: file a proposal using already authorized observations"]
    Q{"Human: authorize exact initial discovery/design scope and revision"}
    S["Agent: discover allowed metadata and draft OpenSpec"]
    R{"Human: review specification revision"}
    B{"Human: explicitly authorize immutable build request"}
    W["Agent: implement and test in isolation; open PR"]
    C{"Human: review implementation and merge"}
    D{"Human: approve this Dev deployment"}
    DW["Isolated worker: deploy approved package to Dev"]
    T{"Human: approve this Test deployment"}
    TW["Isolated worker: deploy approved package to Test"]
    A{"Human: functional acceptance"}
    P{"Human: approve this production deployment"}
    PW["Isolated worker: deploy approved package to production"]
    F["Private evidence and delivery feedback"]
    H["Blocked: record rejection; revise request before fresh approval"]
    I --> Q
    AI --> Q
    Q -->|Not authorized| H
    Q -->|Bounded scope authorized| S --> R
    R -->|Changes requiring renewed scope| Q
    R -->|Accepted| B
    B -->|Not authorized| H
    B -->|Authorized| W --> C
    C -->|Rework within approved scope| W
    C -->|Behavior or scope changed| Q
    C -->|Approved and merged| D
    D -->|Approved| DW --> T
    T -->|Approved| TW --> A
    A -->|Rejected: revise behavior| Q
    A -->|Accepted| P
    P -->|Approved| PW --> F
    D -->|Rejected| H
    T -->|Rejected| H
    P -->|Rejected| H
    H -->|Request renewed scope and review| Q
```

- **Agents may propose issues, not authorize their execution.** A permitted
  proposal may use already authorized observations without build approval,
  only in allowed repositories/visibility, with sanitized public framework
  content and private solution details kept private. Filing grants no new
  source access, discovery, design, build or deployment authority. New
  agent-filed requests remain proposed/awaiting authorized human approval of
  the exact first substantive scope and frozen revision. Bounded discovery
  approval is not build/deployment permission. Author identity, assignment,
  labels, validation, another agent's review or mutable issue text cannot
  approve anything; changed scope requires renewed approval. The live automated
  issue adapter remains unsupported and disabled until this is enforced outside
  the model. The separate offline capture adapter accepts only supplied private
  snapshots and proposed requests; it is not that authenticated live boundary.
- **Specification review/merge is not build permission.** A human decision must
  explicitly authorize the corresponding build request; acceptance or structural
  validation alone cannot start implementation.
- **Implementation review/merge is another human decision.** Agents may propose
  changes and review findings, but never approve or merge their own work.
- **Dev, Test, and production each need independent explicit approval for every
  deployment attempt.** Functional acceptance is not production permission.
  Permitted data loads, scheduling, destructive operations, and recovery must be
  enumerated rather than implied by deployment approval.
- **Authority belongs outside the model.** Approval binds a private immutable
  manifest and exact input/artifact revisions, target baseline, policy, and
  execution profile. Grants are single-use; changed inputs, drift, revocation,
  or a retry require a new applicable request and approval.
- Humans hold configured approval/review/acceptance roles. A one-person pilot may
  combine roles only where policy permits, while recording each decision
  separately. Agents never administer their own protections, approve themselves,
  or receive human approval credentials.

## Setting up your own installation

Today you can prepare an installation and authorize bounded proofs; you cannot
install a complete runtime from this repository. There is no one-command setup,
complete installation configuration schema, or completed cloud
preflight/provisioning workflow. The offline tool below checks local inputs only.

### Prerequisites to decide and verify

- **GitHub:** your own account/organization and repository administration rights;
  an adopter-owned public control repository and private solution repository.
  Explicitly accept the public metadata disclosures above and verify native
  reviewer protections in the actual target control repository.
- **Azure and models:** an adopter-owned subscription, authorized bootstrap
  permissions, billing responsibility, approved Foundry model access and region,
  and explicit execution/cost limits. GitHub AI credits are not assumed to pay
  for direct Foundry calls.
- **Fabric:** tenant access and required administrator approvals; choose capacity
  and workspace mapping for each of Dev, Test, and production. Capacities may be
  shared if compatible and accessible; do not assume a trial or auto-selected
  capacity.
- **Tools and identities:** organization-approved packages, skill sources, and
  task-specific CLI/MCP tools; separate bootstrap, integration, agent, and
  environment deployment identities. Secrets belong in approved secret services,
  not repositories or public Actions logs.

### What you can do now

1. Read the [design](openspec/changes/establish-fabric-delivery-os/design.md)
   and contracts below. Review their assumptions and outstanding work; do not
   treat checklist completion or a specification merge as execution permission.
2. Choose your repository topology, human role assignments, allowed model inputs,
   modules, regions, capacities, and limits. Use your own repositories and
   identities, not the author's installation.
3. Keep installation mappings, source details, policy decisions, and proof
   evidence private; keep only intended reusable material and allowlisted
   control metadata public.
4. Have an authorized human explicitly approve a bounded bootstrap/proof plan
   before performing setup changes. Record its exact scope, revision, allowed
   effects, identities, and cleanup. Readiness or an authenticated session is not
   authorization.

### Manual GitHub App setup

These are preparation steps, **not an installer or permission to activate a
runtime**. Use adopter-owned accounts and repositories throughout. The intended
setup script must eventually collect installation-specific values, automate
supported operations and stop with explicit instructions at human-only steps.
That script and the protected credential uploader are not supplied yet.

1. In GitHub **Settings > Developer settings > GitHub Apps**, register two
   separate Apps. Organizations use their organization settings. Choose distinct
   solution-broker and control-dispatcher names; names are labels, not authority.
   The description's **Write / Preview** tabs are just a text editor.
2. Set **Homepage URL** to your framework/documentation repository URL; a separate
   website is unnecessary. Leave Redirect URI and Setup URL empty, wildcard
   matching off, **Request user authorization (OAuth) during installation** off,
   **Enable Device Flow** off and **Webhook > Active** off. No live webhook
   receiver is provided; leave Webhook URL and Secret empty.
   Keep **Only on this account** selected.
3. Expand **Repository permissions** and set the exact permissions below.
   Leave all other repository permissions, including **Workflows**, and all
   organization, account and enterprise permissions at **No access**.
   Inspect the actual fields: defaults or URL-prefilled forms can differ from
   the intended configuration.

| App | Repository permissions | Installation scope |
| --- | --- | --- |
| Solution broker | Contents, Issues, Pull requests: **Read and write**; Metadata: **Read-only** (automatic) | Only the intended private solution repository |
| Control dispatcher | Actions: **Read and write**; Contents and Metadata: **Read-only** | Only the intended public control repository |

4. Choose **Create GitHub App** and privately record each non-secret **App ID**.
   Registration is separate from installation. GitHub's registration UI can
   require a private key before installation; do not assume there is a key-free
   installation path.
5. **Pause before key-pair/private-key generation.** First establish the approved protected
   local-file/upload/storage path and verify redacted diagnostics with synthetic
   input. Never paste keys, client secrets or tokens into chat, Git, screenshots,
   command-line literals, plaintext parameter files or public Actions. A proposed
   upload path is not a shipped or verified uploader.
   If GitHub shows **Credentials > Client secrets / Key pairs**, choose
   **Key pairs** for the App private key. OAuth client secrets are not PEM
   keys and cannot be converted into them. Save the actual private-key
   download with a `.pem` filename; never manufacture a text-file substitute.
   Revoke any exposed secret through its owner controls without recording its
   value. Do not delete unrelated OAuth credentials.
6. Only after that path is ready, complete protected key enrollment and choose
   **Install App > Only select repositories**, selecting exactly the one
   repository for that App. **Only on this account** does not restrict which of
   that account's repositories can be selected. Never choose All repositories.
   Privately record installation IDs and verify actual numeric identities,
   effective permissions and selected repositories before use.
   Find an installation ID through **Settings > Applications > Installed
   GitHub Apps > Configure**: the plain URL ends in
   `/settings/installations/<installation-id>`. This is not the App ID;
   never share credential pages or OAuth callback/query parameters as evidence.
   A normal CLI login is not automatically an App-authorized API token.
   Report a rejected installation lookup without switching identities,
   broadening scopes or treating the owner's report as authenticated API proof.
   A separately reviewed owner-local verification flow may instead use the
   documented App-JWT endpoints with explicit local confirmation. It must bind
   the reviewed source/private registry and use only a temporary metadata-read
   token covering the installation's full existing selected scope, not a
   repository-narrowed token that hides extra access. Exact repository and
   permission checks, complete enumeration and confirmed token revocation are
   required before a safe receipt. Unknown issuance/cleanup must not retry or
   become success. Such a helper is currently a private pilot, not a released
   public installer; assistants never run its real-key step. No repeat Azure
   enrollment/canary or runtime activation follows from this metadata check.
   Once both safe receipts match the reviewed plan and confirm revocation,
   record completion privately and do not repeat the consumed attempt. Keep
   the original plan/registry inputs frozen and store any verified as-of
   snapshot separately. The snapshot is not a continuous scope guarantee or
   a grant to retrieve/enable credentials or activate a broker/runtime.

App permissions are not the agent sandbox: the solution App's write rights can
permit review/merge operations. A trusted broker must deny those operations,
keep App credentials/tokens away from agents, and limit control dispatch to the
reviewed workflow/ref. Registration, installation and a successful login do not
prove native human-gate enforcement or start any worker.

### Azure setup checkpoints

Before provisioning, inspect the selected subscription's required resource
providers and permissions. A missing provider registration is a separate
subscription-scoped prerequisite, not something an RG-only setup plan may
silently enable. Report the exact namespace and obtain the applicable approval;
do not grant broader rights to make setup pass.

For private Key Vault enrollment, Microsoft documents
[ARM-template secret creation as a control-plane operation](https://learn.microsoft.com/azure/key-vault/general/network-security#firewall-settings).
An approved operator-local helper can pass a protected file in memory as a
secure parameter without opening public vault access or enabling SSH. This is
the proposed ingress design, **not an implemented uploader**. Before real keys,
prove synthetic redaction across parameter/history/provider/error paths; keep
secrets out of outputs, names, tags and derived strings. Control-plane write
success does not prove private data-plane access or authorize credential retrieval.

Keep actual tenant/subscription IDs, repositories, App/installation IDs, endpoints,
capacity choices, secret references and raw evidence in private installation
configuration, never in the reusable public defaults. Reference and preserve
existing resources; do not recreate or relax them to make onboarding easier.

For Bicep-based setup, use **distinct explicit output filenames** for compiled
templates and parameters, such as `infra\main.template.json` and
`infra\main.parameters.json`. With matching source basenames, default output
names can collide and the parameter document can overwrite `main.json`.
Reject missing, swapped or colliding artifacts, changed private bindings and
any unexpected, duplicate, incomplete or non-create effect in an additive
preview. Compare existing ARM IDs case-insensitively; an Ignore/NoChange result
is a preview observation, not post-deployment preservation proof. Bind approval
to the reviewed immutable revision/blob, not platform-dependent CRLF worktree
bytes. These are implementation requirements, not additional shipped commands.

Show actual validation and security-review outcomes before requesting deployment.
If a required scanner is unavailable, state that it **did not run** and disclose
any policy-permitted manual-review exception; never claim an automated clean
scan or silently weaken an enforced protection. Human resource-list approval or
provider registration is not the later risk-acknowledged deployment decision.

### Reproducible setup contract

Every new setup operation must update its OpenSpec contract and this README in
the same change: prerequisites, exact automation or manual UI actions, identity
and permission scope, safe success evidence, failure/pause behavior and recovery
or cleanup. Future parameterized setup scripts must distinguish completed,
human-action-required, blocked and unknown states, resume only after verifying
actual state, and never turn a partial setup into a live-ready success.
Scripted provisioning still requires the applicable reviewed plan and human
authorization; scripts must not perform approvals for a human.

Protected enrollment must be an **operator-local** operation, not a way to
pass real key files through an agent. Reverify a fresh, unexpired synthetic
proof for the exact bindings/code/templates/runtime before key input; use a
separately authorized unique attempt ID for each probe. A private disabled
canary expires but does not automatically delete itself. Check actual App and
owner numeric identities, exact permissions and event subscriptions before
storage. Disabling a vault secret does **not** revoke its GitHub App key.

Use narrowly protected local storage outside Git and reject unsafe paths/ACLs;
per-user Windows ACLs do not isolate against administrators or same-user
processes. Preserve an exclusive pre-write checkpoint, report interrupted or
unverifiable writes as unknown, and recover through read-only verification
rather than automatic resubmission, rotation or journal deletion. Such local
checkpoints are not distributed locks or atomic cloud create-only guarantees.
Read-only recovery must preserve the original writer fingerprint: inspecting
an older attempt with corrected software does not prove a changed writer;
real-key input still requires a separately authorized matching-code probe.
On shared multi-account devices, select the approved cached subscription
identity without changing defaults and verify its authoritative tenant; never
use another identity to evade a denial. These remain public implementation
requirements, not a claim that an enrollment installer is supplied here.

### Use the bounded package locally

Python 3.11 or newer is required. Install from a reviewed checkout using your
organization's approved Python package source:

```powershell
python -m pip install ".[oidc]"
fabric-delivery validate-manifest "D:\PrivateInstallation\manifest.json"
fabric-delivery preflight --manifest "D:\PrivateInstallation\manifest.json" --spend-plan "D:\PrivateInstallation\offline-spend.json"
fabric-delivery preflight-runtime --config "D:\PrivateInstallation\runtime.json"
fabric-delivery self-test-dispatch
fabric-delivery demo-delivery
fabric-delivery compile-sql-bronze ".\examples\sql-bronze.synthetic.json" --output "D:\PrivateInstallation\synthetic-bronze-release"
```

These are placeholder local paths, not files included in this repository.
`python -m fabric_delivery_core` exposes the same commands. Manifest validation
returns 0 only for local schema/current-validity checks. **Preflight never exits
successfully as live readiness:** exit 3 means the requested offline checks
passed but live execution remains unsupported; exit 2 means invalid, missing, or
unknown offline inputs/dependencies. Both commands emit allowlisted JSON with
`execution_enabled: false`, without private identifiers, paths, or input values.
Manifest validation and preflight create no registry/ledger, contact no API, and
accept no credentials. `self-test-dispatch` exercises a real atomic local
grant/reservation/outbox cycle with synthetic fixtures in disposable storage
only. Its exit 0 means that inert exercise passed, not live readiness; it also
reports `execution_enabled: false` and accepts no existing installation files.
`compile-sql-bronze` writes a **new private** artifact directory from explicit
metadata, without contacting Fabric or reading source records. Exit 0 means
compiled-not-deployed, never permission to load data. Its checked-in example is
synthetic; real contracts and generated artifacts must remain private.
`demo-delivery` takes no inputs and joins supplied synthetic intake/skills to the
registry-bound local cycle, including pre-grant refusal and permanent skill/issue
drift. See [the runnable rehearsal and separate Dev pilot boundary](docs/offline-delivery-demo.md).

The [manual owner-local Dev pilot contract](docs/manual-owner-local-dev-pilot.md)
is separate from these offline commands and the unproven hosted governance
runtime. The owner verifies private Dev scope, exact SQLDatabase item Read plus
client-GUID-based contained-user SID and selected-object SELECT (not source
workspace-wide Viewer/ReadData), using the operator portal Share/Read step
because exact sharing write support was not found in the supported public API.
The owner manually runs the notebook with a dedicated Key Vault SQL reader,
never owner/default SQL authentication; secret validity is at most 24 hours.
All exact-column TOP(0) metadata must pass with preserved nullability and strict
types before separately authorized ingestion. The pilot caps reads at 10M rows
per table, queries at 120 seconds and jobs at 30 minutes including queue time;
create-only failures pause for private reconciliation, without overwrite,
automatic job retry or rollback. Supplied verified evidence now records the
completed manual Dev pilot: exact metadata accepted without type/nullability
changes, unchanged compiled worker payload, create-only load Completed and
target-only validation Completed with result Passed for all 10 Delta targets.
The original conditional load/validation approval was sufficient. Private
validator exit/file bytes match; actual row counts remain private. Independent
source-count equality is unavailable because the worker returns no per-table
counts. This is not a shipped installer, hosted/native approval proof or
Test/Prod acceptance.

Read the [operator/schema guide](docs/offline-operator.md) and the component guides:
[authorization](docs/authorization-core.md),
[spend](docs/spend-guardrails.md),
[durable local dispatch](docs/durable-dispatch.md),
[native evidence](docs/native-approval-verifier.md), and
[OIDC](docs/github-oidc-verifier.md). The base authorization/spend package has no
runtime dependencies; optional `github`, `oidc` and `runtime` extras add maintained
libraries. Five runtime APIs are exported without importing the optional SDKs.
SDK tests visibly skip when the runtime extra is missing; such skips are not SDK
proof. `preflight_runtime` is exported alongside the five execution APIs.
Main reports **347 current combined source tests passed, zero skips**, after
the separately scoped Silver corrections. Runtime source is unchanged; its
prior 299 regression/62 focused snapshots remain separate evidence. The initial
stdin runner's Windows-spawn failure was resolved by ordinary
`python -B -m unittest` module execution, without a source fix.
Final actual installed-wheel verification now passes **110 tests, zero skips**,
outside checkout with tests-only `PYTHONPATH` and the real pinned SDK: 31 core/SDK,
19 preflight, 14 operator and 46 separately scoped Silver. Seven implementation
files match tested checkout/wheel bytes. Fresh import loads none of
`agent_framework`, `azure.identity`, `openai`, `httpx2` or `pyspark`; runtime,
preflight and separately scoped Silver exports are available. This is packaging
proof, not live authentication/hosting/model execution or human PR acceptance.
No CLI command approves real work, uses an installation ledger, launches an
agent, contacts a model or deploys anything.

### What still needs implementation and verification

The [implementation checklist](openspec/changes/establish-fabric-delivery-os/tasks.md)
tracks the intended work, not an installer. Remaining integration includes
complete installation configuration/cloud preflight and approved provisioning.
The next trusted-adapter boundary is an authoritative private issue/request/policy
registry plus proven App separation, private input revalidation, and a
fail-closed join of native human-review and signed OIDC observations. Neither
observer currently issues grants; a signed GitHub token does not sign private
workflow inputs. Actual installation federation still needs a separately
authorized live-token proof.

The separately authorized [offline request/policy registry](docs/offline-request-registry.md)
now implements local immutable admission and permanent denial only. This is a
partial storage foundation, not the authenticated live registry or policy
administration. The separately authorized
[four-file coordinator](docs/offline-registry-dispatch.md) joins supplied proposal
consistency with already recorded grants locally; it does not authenticate the
private input a human approved or supply the native/OIDC/evidence-to-grant join.

The local outbox now commits grant consumption, maximum cost reservation and
ready work together, with one worker claim and conservative crash/unknown
handling. This does not supply a live dispatcher: trusted adapter/worker
integration, actual storage/recovery proof, ongoing cancellation and
target-conflict control remain required before external effects. The isolated Microsoft
Agent Framework/Foundry integration, mediated tools and trusted usage reporting,
independently approved stage deployment workers, and complete live ingestion,
Lakehouse, semantic-model and report delivery still need implementation.
The first bounded SQL-to-Bronze artifact compiler is now present; its create-only
behavior is not an implicit choice for any private solution. Real discovery,
identity/runtime acceptance, deployment/load integration, Silver/Gold logic and
semantic/report delivery remain outstanding.

These need separately authorized builds/bootstrap work and end-to-end negative
tests before activation. A local core or passing native gate does not close
those gaps. Only after integration is verified should an adopter request the
separate Dev, Test, acceptance, and production decisions in the lifecycle above.
Do not bypass a missing permission, licensing restriction, or unknown policy.

### Bounded direct-model runtime: local software scope only

The human explicitly authorized **code, specifications and local tests of a real
Microsoft Agent Framework/Foundry direct-model runtime on 2026-11-29**, not
provisioning, paid inference, new permissions or Bronze changes. This is a Python
SDK library, **not a Foundry hosted-agent deployment workflow**. `azd` is absent;
no azd workflow or unapproved installer may run. No live runtime CLI/installer or
live-ready preflight success is introduced. Existing commands remain offline.

Use `fabric-delivery preflight-runtime --config <private-file>` (or
`python -m fabric_delivery_core preflight-runtime --config <private-file>`) for
read-only local configuration, exact five SDK metadata pins and actual worker
snapshot readability checks. JSON remains `schema_version: 1`, `scope:
offline_only`, `execution_enabled: false`, `live_execution: unsupported`, with
boolean `offline_checks_passed`. Exit **3** means all local checks passed but
live execution remains blocked; exit **2** means local checks failed.
No MI, SDK client, Agent, child process, network/model call or state/ledger write
is performed. Metadata/readability is not authenticated supply chain, identity,
input/claim freshness, host/ACL, expertise or ledger integration proof. All six
fixed live blockers are listed in the runtime guide below.

Read the [runtime guide](docs/bounded-agent-runtime.md) and
[separate checklist](openspec/changes/build-bounded-foundry-agent-runtime/tasks.md).
Manual host prerequisites and pause points are:

1. Keep reviewed endpoint/deployment/API version, explicit managed-identity
   tenant/client/object IDs, instructions and finite bounds in private adopter
   configuration. The version-1 endpoint is a canonical public-cloud
   `https://resource.openai.azure.com` origin; private DNS must retain that origin.
   No human/parent Azure CLI credential fallback or new IAM grant is allowed.
2. Use only already authorized D: local tooling. The parent completed the
   user-confirmed protected-feed installation in a D: Python environment:
   `agent-framework-core==1.26.0`, `agent-framework-openai==1.18.2` and
   `azure-identity==1.25.3`, with resolved `openai==3.57.0` and `httpx2==2.16.2`,
   through `https://packagefeedproxy.microsoft.io/pypi/simple`. The parent inspected
   actual SDK source/signatures, not stale documentation. SDKs are the optional
   `runtime` extra; this guide authorizes no additional installation.
3. Prove private ACLs and reliable local filesystem semantics outside Git.
   A child process is a deadline boundary, not a security sandbox. Review exact
   manifest/claim/profile/input/worker-byte bindings and host input policy before
   any separately authorized invocation; typed objects alone are not authority.
4. Preserve the exclusive execution-ID intent and private payload/result files.
   Cancellation/deadline termination applies only to the owned local PID. A
   failed or ambiguous attempt cannot be retried, adopted, overwritten or refunded
   automatically. Pause for authorized private reconciliation; never delete an
   intent to revive an execution ID.
5. Parent's ten real-SDK HTTP mock tests verify the caller-owned
   `AsyncAzureOpenAI`, `OpenAIChatCompletionClient` and `Agent(client=..., tools=None)`.
   The guard locks origin/path/API version/deployment/prompt/instructions, excludes
   API keys and permits at most one POST, without redirect or 429 retry.
   SDK `max_tokens` becomes wire `max_completion_tokens`; `store` is false.
   SDK tool choice is none, but redundant wire `tool_choice` is omitted when
   no tools are declared: the guard accepts missing/none only with no tools.
   Explicit-MI token checks cover AAD tenant/client/object/audience/lifetime
   context, not JWT-signature or native-grant proof. Human/API-key environment
   fallback is refused and credential/HTTP closure is asserted locally.
   Current combined source validation passes 347 tests; final actual installed-
   package verification passes 110 outside checkout, both without skips.
   Neither proves installed-host/
   IAM, live authentication or server cancellation.
   Keep those live boundaries, provider billing, authoritative native-
   approval/ledger joining and human PR review pending until separately
   evidenced/approved.
   Complete provider input/output/total integer usage is mandatory, not estimated
   or defaulted to zero; truncated generation is not success. Unpaired-surrogate
   output now persists a closed failure reason. Output caps and post-response total-token denial are not
   hard total-token or infrastructure invoice caps. No automatic ledger settlement,
   outbox completion, grant issuance or refund follows a runtime result.

## Contract reference

Draft proposals live under `openspec/changes`. They remain unapproved until a
human explicitly reviews the applicable revision. OpenSpec validation checks
document structure; it does not prove security or authorize implementation.
The [bounded runtime proposal](openspec/changes/build-bounded-foundry-agent-runtime/proposal.md)
records the separate 2026-11-29 software authorization; its
[design](openspec/changes/build-bounded-foundry-agent-runtime/design.md) and
[behavior contract](openspec/changes/build-bounded-foundry-agent-runtime/specs/bounded-agent-runtime/spec.md)
do not authorize live effects or promote the broader runtime milestones.

The separate [Teams experience proposal](openspec/changes/add-teams-experience-layer/proposal.md)
adds optional conversational intake, private issue/PR feedback and navigation to
human review. GitHub remains the governance backbone; Teams does not authorize
execution. Standard GitHub app and Channel Agent/MCP support are verified
separately. This is specification-only: no Teams integration is implemented or
activated. See its [design and source verification](openspec/changes/add-teams-experience-layer/design.md),
[behavior contract](openspec/changes/add-teams-experience-layer/specs/teams-experience/spec.md)
and [separate review/build checklist](openspec/changes/add-teams-experience-layer/tasks.md).

- [GitHub lifecycle and revision-linked feedback](openspec/changes/establish-fabric-delivery-os/specs/github-lifecycle/spec.md)
- [Human authorization and single-use requests](openspec/changes/establish-fabric-delivery-os/specs/human-authorization/spec.md)
- [Onboarding and workspace choices](openspec/changes/establish-fabric-delivery-os/specs/onboarding/spec.md)
- [Independent distribution and reviewed upgrades](openspec/changes/establish-fabric-delivery-os/specs/distribution/spec.md)
- [Agent isolation and deterministic deployment](openspec/changes/establish-fabric-delivery-os/specs/agent-execution/spec.md)
- [Privacy and model-input boundaries](openspec/changes/establish-fabric-delivery-os/specs/information-boundaries/spec.md)
- [Approved skill sources and reproducible snapshots](openspec/changes/establish-fabric-delivery-os/specs/skills-and-tools/spec.md)
- [Finite execution spend and trusted accounting](openspec/changes/establish-fabric-delivery-os/specs/spend-guardrails/spec.md)

The proposed automatic skill refresh does not upgrade framework code, control
workflows, authorization policy, or permissions. Framework/control upgrades
remain separate, reviewed, pinned changes.
