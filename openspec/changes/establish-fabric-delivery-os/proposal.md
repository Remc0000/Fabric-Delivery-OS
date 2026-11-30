## Why

Fabric teams need a reproducible path from an issue to a tested data solution
without giving agents authority to approve their own work. The framework must
be independently installable and support GitHub Free without exposing private
solution code or substituting agent judgment for human authorization.

The current [GitHub-native v1 baseline](../../../docs/github-native-v1.md) and
[release change](../rebaseline-github-native-v1/proposal.md) supersede earlier
mandatory Foundry/three-repository assumptions. First deliver and prove clean
independent installation; resource/repository retirement is a later separately
approved exact plan. The historical implementation boundaries below remain.

### Current implementation boundary

The original proposal below is broader than the implemented slice. Explicit human
authorization on 2026-11-17 permits the Python immutable-request/authorization
core build and later separately scoped software continuations. The combined
package provides validated frozen manifests and local-file SQLite single-use
claims, finite local spend accounting, native/OIDC observations and offline
input/import preflight. It does not implement the trusted native-review/OIDC/
private-input grant join, live installation federation, worker scheduling,
models or cloud provisioning.
See [the core guide](../../../docs/authorization-core.md). Remaining proposal
work and every deployment still need their applicable human authorization.

The directly dependent, separately authorized continuation adds a read-only
GitHub native-approval evidence observer. It verifies private registry and
API identity/policy/history bindings but issues no execution grant; bypass
state, human credential provenance, and federation remain unsupported.
See [its boundaries](../../../docs/native-approval-verifier.md).

A further directly dependent software slice validates GitHub OIDC signatures
and exact signed workload context using maintained JWT/crypto libraries and
official public JWKS. It does not infer a subject format, sign private inputs,
join native-review evidence into a grant, prove App provenance, or claim live
installation federation. See [the OIDC guide](../../../docs/github-oidc-verifier.md).

The main-based integration combines these components and spend accounting in
one package while preserving the separately merged onboarding/lifecycle README.
The [offline operator](../../../docs/offline-operator.md) validates local
manifests, optional spend-plan arithmetic/bindings and supported imports without
credentials, API calls or ledger writes. Preflight always reports live execution
unsupported; no joined authorization or dispatch is inferred from co-packaging.

The explicit 2026-11-18 software continuation adds a
[single-host transactional outbox](../../../docs/durable-dispatch.md), reusing
authorization/spend checks for atomic consumption/reservation/ready state,
one non-reclaimable worker claim and coordinated trusted final usage. Its
input-free synthetic self-test is executable locally but grants no installation
authority. Live evidence/identity adapters, isolated workers, cloud recovery
proof and Fabric delivery remain unsupported.

## What Changes

- Target pinned public framework assets and private solutions, with a separate
  public control repository only where the verified protection profile requires it.
- Define issue-to-specification, approved build, separately approved stage
  deployments, user acceptance, feedback, and delivery evidence.
- Automatically admit authenticated authorized-human issues to bounded analysis
  and draft specifications under installed project policy, without another
  initial approval click; retain later build, merge and deployment decisions.
- Use explicit GitHub-account approval for those later human decisions without
  supplemental WebAuthn, a dedicated security key or login-method attestation;
  preserve native protection and immutable request bindings.
- Treat acceptance of the exact current specification as authorization for its
  corresponding bounded build, without a second build click; keep human PR
  review/merge and exact-target deployments separate.
- Permit allowed sanitized agent-filed proposals from already authorized
  observations, with no new access/work authority until an authorized human
  approves the exact first substantive scope/revision; preserve later gates.
- Select GitHub Copilot Automations for native model work and Actions for
  controlled orchestration/tests and separately approved fixed deployment.
  Keep Azure/Foundry hosting optional; retain actual public control runs where
  the selected plan/policy requires native required reviewers there.
- Define human roles, least-privilege workload identities, immutable requests,
  failure handling, and controls against approval reuse.
- Define onboarding, automatic skill updates, solution-specific data policies,
  modular Fabric delivery, and reviewed framework releases.
- Require parameterized onboarding and independent clean-install proof before
  reproducible release acceptance; preserve existing resources/repos meanwhile.
- Establish an approval-only smoke test as the first implementation milestone,
  before attempting the complete reference data solution.

This is a behavior contract, not by itself implementation authorization. Public
control processing is an explicit architecture choice with public timing and
workflow metadata, not a way to make private GitHub Free features available.

## Capabilities

### New Capabilities

- `github-lifecycle`: Issues, specifications, reviews, feedback, and audit evidence.
- `human-authorization`: Human-only, version-bound build and deployment approval.
- `agent-execution`: Isolated role-based workers, model calls, tools, and limits.
- `onboarding`: Capability checks, identities, workspace choices, and approved setup.
- `skills-and-tools`: Required expertise, automatic updates, and bounded tool access.
- `information-boundaries`: Private solution state and controlled model/public output.
- `fabric-delivery`: New and existing Fabric solutions, stage promotion, and recovery.
- `distribution`: Per-adopter installation, configuration, releases, and evolution.
- `spend-guardrails`: Finite pre-effect reservations, trusted final usage and durable breach freeze.

### Modified Capabilities

None. There are no accepted baseline specifications yet.

## Impact

The future implementation touches GitHub Apps, Copilot Automations and Actions,
Fabric APIs, required workload identities, optional Azure/Foundry hosting, and skill
sources. The original proposal added specifications and review tasks; the bounded
package above is not the full runtime described by this proposal. Installation
control and the private reference solution have separate OpenSpec proposals
that depend on this contract. No dependencies, executable workflows, tenant
settings, credentials, or Fabric resources are installed by this proposal.
