## Status and interpretation

The human requested specification work on 2026-11-26, not an integration build.
Originally only the document preparation below was complete. Validation is structural, not
human acceptance, tenant readiness, or authority to activate anything.

2026-11-30 continuation: the human separately authorized a bounded offline first
slice. `fabric_delivery_teams_intake` now implements supplied-envelope validation,
private draft/correlation and supplied-capture matching with synthetic proposed-only
E2E tests. See [the guide](../../../docs/offline-teams-intake.md) and
[matching tasks](../specify-offline-teams-intake/tasks.md#4-separately-authorized-2026-11-30-offline-first-implementation).
This does not complete the live integration sections below or their prerequisites.

## 1. Specification preparation and human review

- [x] 1.1 Record Teams experience scope, existing governance/privacy dependencies, explicit exclusions, official references, and unverified Channel Agent writes.
- [x] 1.2 Define observable intake, notification, identity, stale/replay denial and approval-navigation scenarios; link the proposal from existing framework documents.
- [ ] 1.3 Obtain human review of the exact specification revision and record open capability/policy decisions.
- [ ] 1.4 Obtain separate explicit authorization for a bounded integration build, its repositories, data access, effects and test plan.

## 2. Route-specific prerequisite proof (depends on 1.3 and 1.4)

- [ ] 2.1 Select standard GitHub app, Channel Agent/MCP, or both; verify actual app/tool support, licensing, tenant rollout, channel membership, IT consent and least-privilege GitHub access.
- [ ] 2.2 Verify private repository routing, actual human identity mapping, audience/guest/shared-channel policy, approved model inputs, source links, previews, notification controls and secret storage.
- [ ] 2.3 Prove the selected route cannot invoke unapproved GitHub cloud-agent work, bypass initial discovery authorization, administer control gates or use delivery credentials.
- [ ] 2.4 Record exact private installation configuration and an approved live-proof/cleanup plan; leave unsupported routes blocked and preserve GitHub-only use.

## 3. Bounded intake build and proof (depends on 2.1 through 2.4)

- [ ] 3.1 Implement confirmed, minimal user-supplied intent capture, immutable route/correlation records and verified issue receipts through the approved private issue adapter.
- [ ] 3.2 Verify wrong/public destination, prefilled-repository drift, unauthorized user, sensitive message/link/attachment and prompt-injection denial without additional source discovery.
- [ ] 3.3 Verify duplicate delivery, post-submission timeout reconciliation, changed source-message revision and explicit unknown/failed creation status without duplicate issues.
- [ ] 3.4 Verify issue creation remains awaiting initial scope authorization and cannot start analysis, build, model work or Fabric effects.

## 4. Feedback and human navigation (depends on 3.1 through 3.4)

- [ ] 4.1 Implement authoritative revision-linked, allowlisted progress and issue/PR/checkpoint deep links with publication-time audience checks.
- [ ] 4.2 Verify delivery retries/out-of-order events, inaccessible private links, guest/audience drift, unsafe unfurls and notification failures do not expose content, falsify state or replay execution.
- [ ] 4.3 Implement decision navigation only; verify chat approval, cards, comments, labels, closure, OAuth and agent identity cannot issue grants or substitute native approval.
- [ ] 4.4 Verify stale/revoked requests, wrong human/action/installation and changed artifact/policy remain blocked at the trusted review boundary.

## 5. Separately authorized demonstration and acceptance (depends on section 4)

- [ ] 5.1 Obtain exact live pilot authorization before app changes, subscriptions, MCP consent or private issue creation; use synthetic incident details and record cleanup.
- [ ] 5.2 Demonstrate Teams report -> private issue -> authorized analysis -> specification/build decision -> PR/tests -> implementation review, with every pending checkpoint shown honestly.
- [ ] 5.3 Demonstrate independent Dev/Test/acceptance/production checkpoints only under separately approved plans; intake or build approval cannot deploy Fabric.
- [ ] 5.4 Obtain human integration acceptance and document tested versions, limitations, privacy evidence, revocation and GitHub-only fallback.

## 6. Deferred custom decision bridge

- [ ] 6.1 If explicitly requested later, draft and obtain separate design/build authorization for authenticated Teams decision submission; do not infer this scope from the navigation UX.
- [ ] 6.2 Before activation prove exact human/revision/action binding, private durable evidence, expiry/revocation, atomic replay denial and preservation of native control gates without human credential delegation.
