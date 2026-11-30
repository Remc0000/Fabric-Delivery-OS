# Optional legacy reference: manual two-App, public-Control and Azure setup

This guide retains the manual preparation procedures previously published in
the main README. It is **historical/optional technical reference, not the
GitHub-native v1 quickstart, a shipped installer, or authorization to perform
setup**. The two-App/public-Control/private-Azure-host topology is not a
universal installation requirement.

Start new adoption with the [adopter guide](adopter-guide.md) and
[active baseline](github-native-v1.md). Foundry/private custom model hosting is
optional in native v1. Keep existing installations, resources and evidence
until delivery and independent reproducibility are accepted; retirement then
needs a separately approved exact plan. This document does not supersede
mandatory shutdown, spending or security policies.

## Profile and prerequisites

The earlier topology separated a public reusable framework, an adopter-owned
public installation Control repository and an adopter-owned private solution
repository. Models and private solution material belonged on private,
adopter-owned compute; public Control provided only trusted gate/dispatch
functions. That private-host profile used approved Foundry deployments, unlike
the intended native-v1 default of Copilot Automations and Actions.

Before choosing or operating this profile, verify:

- Your own GitHub accounts/organization, repository administration rights,
  designated human approvers and effective native reviewer protections.
- Acceptance of public workflow/run existence, timing, stage and actor metadata.
  Public Control receives only opaque references and allowlisted status—not
  private mappings, manifests, code, prompts, records, model output or raw logs.
  If that disclosure is unacceptable, do not activate this topology.
- Protection where the job actually runs. For the public-Control approach used
  with GitHub Free, protected jobs run in that Control repository itself;
  importing a public reusable workflow into a private caller does not transfer
  reviewer or secret protections. Verify current plan support, reviewer
  eligibility, bot/ref restrictions and administrative bypass behavior.
- For the selected Azure-host profile only: an adopter-owned subscription,
  authorized bootstrap permissions, billing responsibility, approved model
  access/region and explicit cost/execution limits. GitHub credits do not pay
  for or cap direct Foundry calls.
- Fabric tenant/admin approvals and explicit capacity/workspace mappings for
  each intended environment. Shared capacity must be compatible and accessible;
  do not assume a trial, automatic capacity choice or unspecified later stages.
- Approved package/skill/tool sources and separate bootstrap, integration,
  model-host and target deployment identities. Azure hosting alone does not
  establish downstream tool/model compliance with tenant or regional policy.

Review the applicable design/contracts and outstanding work first. Keep
installation configuration and detailed evidence private. Obtain an authorized
human's exact bounded bootstrap/proof plan before resource or permission changes:
scope, revision, allowed effects, identities, limits and cleanup all matter.
Readiness, registration and login are not authorization.

## Manual GitHub App setup

These are preparation steps, **not an installer or permission to activate a
runtime**. Use adopter-owned accounts and repositories throughout. A setup script
and protected credential uploader are not supplied by these instructions.

1. In GitHub **Settings > Developer settings > GitHub Apps**, register two
   separate Apps. Organizations use their organization settings. Choose distinct
   solution-broker and control-dispatcher names; names are labels, not authority.
   The description's **Write / Preview** tabs are just a text editor.
2. Set **Homepage URL** to your framework/documentation repository URL; a separate
   website is unnecessary. Leave Redirect URI and Setup URL empty, wildcard
   matching off, **Request user authorization (OAuth) during installation** off,
   **Enable Device Flow** off and **Webhook > Active** off. No live webhook
   receiver is provided by this procedure; leave Webhook URL and Secret empty.
   Keep **Only on this account** selected.
3. Expand **Repository permissions** and set the exact permissions below.
   Leave all other repository permissions, including **Workflows**, and all
   organization, account and enterprise permissions at **No access**.
   Inspect the actual fields: defaults or URL-prefilled forms can differ from
   the intended configuration.

| App | Repository permissions | Installation scope |
| --- | --- | --- |
| Solution broker | Contents, Issues, Pull requests: **Read and write**; Metadata: **Read-only** (automatic) | Only the intended private solution repository |
| Control dispatcher | Actions: **Read and write**; Contents and Metadata: **Read-only** | Only the intended public Control repository |

4. Choose **Create GitHub App** and privately record each non-secret **App ID**.
   Registration is separate from installation. GitHub's registration UI can
   require a private key before installation; do not assume a key-free
   installation path.
5. **Pause before key-pair/private-key generation.** Establish the approved
   protected local-file/upload/storage path and verify redacted diagnostics with
   synthetic input first. Never paste keys, client secrets or tokens into chat,
   Git, screenshots, command-line literals, plaintext parameter files or public
   Actions. A proposed upload path is not a shipped or verified uploader.
   If GitHub shows **Credentials > Client secrets / Key pairs**, choose
   **Key pairs** for the App private key. OAuth client secrets are not PEM keys
   and cannot be converted into them. Save the actual private-key download with
   a `.pem` filename; never manufacture a text-file substitute. Revoke exposed
   secrets through their owner controls without recording their values.
   Do not delete unrelated OAuth credentials.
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

A normal CLI login is not automatically an App-authorized API token. Report
a rejected installation lookup without switching identities, broadening scopes
or treating the owner's report as authenticated API proof.

A separately reviewed operator-local verification flow may instead use
documented App-JWT endpoints with explicit local confirmation. It must bind the
reviewed source/private registry and use only a temporary metadata-read token
covering the installation's full existing selected scope—not a
repository-narrowed token that hides extra access. Exact repository/permission
checks, complete enumeration and confirmed token revocation are required before
a safe receipt. Unknown issuance or cleanup must not retry or become success.
Such a flow is not supplied here as a released public installer; assistants
must not run its real-key step.

No repeat Azure enrollment/canary or runtime activation follows from that
metadata check. Once both safe receipts match the reviewed plan and confirm
revocation, record completion privately and do not repeat the consumed attempt.
Keep original plan/registry inputs frozen and store any verified as-of snapshot
separately. A snapshot is not a continuous scope guarantee or a grant to retrieve
or enable credentials, a broker or a runtime.

App permissions are not the agent sandbox: the solution App's write rights can
permit review/merge operations. A trusted broker must deny those operations,
keep App credentials/tokens away from agents, and limit control dispatch to the
reviewed workflow/ref. Registration, installation and successful login do not
prove native human-gate enforcement or start any worker.

## Azure setup checkpoints

Before provisioning, inspect the selected subscription's required resource
providers and permissions. Missing provider registration is a separate
subscription-scoped prerequisite, not something an RG-only setup plan may
silently enable. Report the exact namespace and obtain applicable approval;
do not grant broader rights to make setup pass.

For private Key Vault enrollment, Microsoft documents
[ARM-template secret creation as a control-plane operation](https://learn.microsoft.com/azure/key-vault/general/network-security#firewall-settings).
An approved operator-local helper can pass a protected file in memory as a
secure parameter without opening public vault access or enabling SSH. This is
the proposed ingress design, **not an implemented uploader**. Before real keys,
prove synthetic redaction across parameter/history/provider/error paths; keep
secrets out of outputs, names, tags and derived strings. Control-plane write
success does not prove private data-plane access or authorize credential retrieval.

Keep actual tenant/subscription IDs, repositories, App/installation IDs,
endpoints, capacity choices, secret references and raw evidence in private
installation configuration, never reusable public defaults. Reference and
preserve existing resources; do not recreate or relax them to ease onboarding.

For Bicep setup, use **distinct explicit output filenames** for compiled
templates and parameters, such as `infra\main.template.json` and
`infra\main.parameters.json`. With matching source basenames, default output
names can collide and the parameter document can overwrite `main.json`.
Reject missing, swapped or colliding artifacts, changed private bindings and
unexpected, duplicate, incomplete or non-create effects in an additive preview.
Compare existing ARM IDs case-insensitively; Ignore/NoChange is a preview
observation, not post-deployment preservation proof. Bind approval to the
reviewed immutable revision/blob, not platform-dependent CRLF worktree bytes.
These are implementation requirements, not additional shipped commands.

Show actual validation and security-review outcomes before requesting deployment.
If a required scanner is unavailable, state that it **did not run** and disclose
any policy-permitted manual-review exception; never claim an automated clean
scan or silently weaken an enforced protection. Human resource-list approval or
provider registration is not the later risk-acknowledged deployment decision.

## Reproducible setup and recovery contract

Every new setup operation must document its applicable specification,
prerequisites, exact automation or manual UI actions, identity/permission scope,
safe success evidence, failure/pause behavior and recovery/cleanup in the same
change. Future parameterized scripts must distinguish completed,
human-action-required, blocked and unknown states, resume only after verifying
actual state, and never turn partial setup into live-ready success. Scripted
provisioning still requires the reviewed plan and human authorization;
scripts must not perform approvals for a human.

Protected enrollment must be **operator-local**, not a way to pass real key
files through an agent. Reverify a fresh, unexpired synthetic proof for exact
bindings/code/templates/runtime before key input; use a separately authorized
unique attempt ID for each probe. A private disabled canary expires but does not
automatically delete itself. Check actual App/owner numeric identities, exact
permissions and event subscriptions before storage. Disabling a vault secret
does **not** revoke its GitHub App key.

Use narrowly protected local storage outside Git and reject unsafe paths/ACLs;
per-user Windows ACLs do not isolate against administrators or same-user
processes. Preserve an exclusive pre-write checkpoint, report interrupted or
unverifiable writes as unknown, and recover through read-only verification
rather than automatic resubmission, rotation or journal deletion. Local
checkpoints are not distributed locks or atomic cloud create-only guarantees.

Read-only recovery must preserve the original writer fingerprint: inspecting
an older attempt with corrected software does not prove a changed writer;
real-key input still requires a separately authorized matching-code probe.
On shared multi-account devices, select the approved cached subscription
identity without changing defaults and verify its authoritative tenant; never
use another identity to evade a denial. These remain public implementation
requirements, not a claim that an enrollment installer is supplied here.

## Related bounded references

- [Private-host software and its independent live prerequisites](private-agent-host.md)
- [Native approval broker](native-approval-broker.md)
- [Control run linkage](control-run-link.md)
- [Fixed Control HTTP transport](fixed-control-http-transport.md)
- [Current human approval semantics](github-human-approval.md)
- [Release, reproducibility and exact retirement gates](github-native-v1.md)
