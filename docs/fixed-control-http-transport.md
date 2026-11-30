# Fixed control HTTP transport (software only)

`fabric_delivery_control_http.FixedControlHTTPTransport` supplies the concrete
HTTP boundary for the existing [once-attempt control run-link
store](control-run-link.md). It is optional and privileged, not a model tool,
authenticated ingress, token minter, native approval or grant issuer. Importing
it does not load requests or create a session. No live dispatch was performed.

## Exact scope

Construction clones/revalidates one existing `DispatchContract` and lazily
creates a requests Session using only a supplied external
`GitHubInstallationToken` provider. No human/CLI/netrc/proxy/cookie fallback is
used. Only fixed `https://api.github.com/` is mounted, with zero retries,
`trust_env: false`, explicit TLS verification and no redirects. Credentials
never occur in FixedRequest objects or returned receipts. Cookies are cleared
before and after every request; response cookies/private headers are omitted.
The installation-token format is not App identity or enrollment proof.

`send(FixedRequest)` permits only the exact repository, numeric workflow,
workflow contents at the pinned full commit, exact branch ref, numeric known
run, or workflow-dispatch URL for that contract. Generated headers must match
exactly, including API **2026-03-10**. The POST body must equal existing
`dispatch_body` canonical bytes: exact branch plus one generated 32-character
opaque input. Extra private fields, changed refs/commits, list/search/adoption
routes, other methods/headers/queries and malformed packets are denied before
the provider or HTTP call.

The transport returns the existing raw `FixedResponse`. Existing status,
JSON/duplicate/header/content/run/drift checks and durable intent handling are
unchanged. Relevant duplicate headers are preserved rather than collapsed.
Response bytes are bounded to 1 MiB; credentials and headers are bounded too.
Clock/token observations occur before/after request and at chunk boundaries
within 30 seconds. Per-connect/read timeouts are 5/20 seconds. These checks are
**not hard cancellation**: a stalled read can finish or time out after the
window and then be refused; a POST may already have had an effect.

## Use only behind existing durable intents

```python
from fabric_delivery_control_http import FixedControlHTTPTransport

# Every value below is supplied by the separately reviewed trusted host.
with FixedControlHTTPTransport(contract, installation_token_provider,
                               clock=trusted_clock) as transport:
    receipt = store.dispatch_once(contract, request, transport,
                                  clock=trusted_clock)
```

The transport itself is stateless: direct `send()` has no durable once-only
dedupe. Do not expose it to callers/models or use it instead of RunLinkStore.
POST failure, redirect, legacy 204 or malformed response remains UNKNOWN in
the existing burned attempt; no token refresh, HTTP retry, run search,
lookup/adoption/repair or new grant follows. A fresh caller request ID is not
authenticated manifest dedupe.

## Evidence and live gates

Ten focused cases passed using actual requests/urllib3 response objects with
the Session HTTP boundary mocked, synthetic provider tokens and disposable
run-link files. No real socket was opened. Durable integration exercised one
synthetic POST, exact run registration and timeout/legacy/redirect uncertainty
with repeat attempts burned. This is not a real HTTP wire, live App identity,
native review or authenticated first-human-scope proof.

Independent static security review of the new boundary and necessary existing
DTO/token/store context found no high-confidence exploitable vulnerabilities.
It did not rerun tests, make network calls or inspect private installation state.

App/provider/policy/clock/host provenance, exact installation enrollment and
rights, authenticated admission, protected storage, native GitHub AND WebAuthn,
issuer/importer, human implementation review and separate live dispatch/
deployment acceptance remain required. Existing core/read-client/CLI/store APIs
and all authority denials remain unchanged.

Sources: [Workflow dispatch 2026-03-10](https://docs.github.com/en/rest/actions/workflows?apiVersion=2026-03-10#create-a-workflow-dispatch-event)
documents HTTP 200 with `workflow_run_id`, `run_url`, `html_url`;
[workflow runs](https://docs.github.com/en/rest/actions/workflow-runs?apiVersion=2026-03-10#get-a-workflow-run)
is the exact known-run metadata source. The unrelated GET-only issue observer's
supported 2022-11-28 client is unchanged.
