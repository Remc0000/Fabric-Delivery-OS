# Current human approval route: GitHub

On 2026-11-30 the owner explicitly removed the supplemental WebAuthn requirement.
The selected route trusts GitHub's authentication of the configured human
account and that account's explicit approval of the specific requested action.
No separate Delivery OS WebAuthn confirmation, dedicated security key, passkey
enrollment or independent login-method attestation is required.

GitHub may apply its own account or organization authentication requirements.
This choice neither disables those requirements nor claims biological presence,
hardware custody or an independently attested login method. Account/session
compromise remains a risk of the chosen GitHub-account trust boundary.

## An issue starts analysis and draft specifications

The owner clarified that an authorized human creating an issue in a configured
repository is the request to start bounded analysis and specification drafting.
The installed intake policy preauthorizes that initial profile; no second
approval click or protected-environment review is required before that work.

The trusted adapter must authenticate the issue's GitHub origin and immutable
human author ID, check repository/installation eligibility, freeze the exact
issue revision and input, and bind the policy, permitted metadata/repository
reads, proposal outputs, model and finite cost/time/token limits before enqueue.
An author display name or `User` label alone is not authenticated ingestion.
Missing or unclear business intent should produce questions or an explicitly
qualified draft, not invented definitions or broader permissions.

Allowed outputs are private analysis, issue questions/comments and draft specs
or a proposal branch/PR where the configured profile permits them. They are not
accepted specs or implementation. No automatic merge, implementation-code/config
change, deployment, Fabric data write or permission expansion follows. Source
records/secrets remain excluded from model input. New access outside policy
requires explicit approval rather than being inferred from issue wording.

An agent/App-created issue cannot authorize its own substantive work. It remains
a proposal until an authorized human requests the bounded scope. Duplicate,
edited, revoked or replayed events must be checked against immutable request
state; do not overwrite or automatically repeat an already attempted request.

## What still needs a later explicit decision

Being logged in, an issue label or a model's recommendation is not build or
deployment approval. The human issue authoring described above authorizes only
the initial bounded proposal work. An authorized configured reviewer must
explicitly approve the exact frozen scope, revision, effects and target through
the applicable GitHub gate before building or deployment. Under the selected
[GitHub-native v1 policy](github-native-v1.md), accepting the exact current
specification also authorizes that corresponding bounded build. There is no
second human build click. Technical admission still verifies immutable scope,
revision/effects, runtime/policy, freshness, limits and once-attempt state;
generic document approval without that binding does not start implementation.
Human PR review/merge and each exact-target deployment remain separate.
Feedback or changed scope invalidates affected acceptance. Historical approvals
are not replayed for newly enabled builds.

The trusted integration must authenticate GitHub evidence, check immutable
reviewer identity and the exact installation/request/run/attempt/environment
binding, revalidate native protection and reject rejection, drift, expiry,
revocation and replay for that gated action. A generic login token, arbitrary
comment or `approved=true` payload cannot stand in for that gate.

Private scope, input, proposal and artifact details stay in the private solution.
Where selected, public control receives only opaque correlation and allowlisted
status; changing the human assurance route does not permit public issue content
or model output.
Agents must not receive the person's credentials, approve work, merge their own
PRs or alter effective permissions or native protections.

## Human authentication is not workload authorization

Passkeys and Windows Hello concern the person's sign-in. Analysis and execution
services use their own workload identities, not the human's token. Model access
and Fabric access are independently scoped; an analysis identity does not
automatically receive Fabric permissions. Fabric operations use a supported
Entra application/service principal or managed identity where supported, with
only the reviewed target rights. Display names do not each require an identity.

## Implementation boundary

This is the current desired approval contract, not a deployed issuer or a
completed issue-to-agent flow. The existing native/OIDC/broker observers and
optional external-authority libraries retain their exact APIs, denial behavior
and evidence claims. Their historical credential-provenance blocker strings
are not a new requirement to buy a security key.

A separately reviewed trusted integration must admit authenticated human issues
to the bounded initial lane and bind later GitHub approvals to their applicable
one-attempt authorization/dispatch lifecycle. Do not fabricate an initial native
approval, reviewer click or protected run to fit a legacy API.
Changing a specification, disabling WebAuthn or possessing a typed evidence
object does not implement that integration. Actual host, native protection,
machine identity, model/Fabric permissions, budgets and deployment gates remain.

The optional WebAuthn verifier/enrollment software and its historical test
evidence are retained unchanged. Its completion and enrollment are not
prerequisites for this GitHub-account route.
