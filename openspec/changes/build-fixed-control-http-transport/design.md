## Design

An optional stdlib-only import lazily constructs an explicit requests Session.
The session ignores ambient auth/proxy/netrc, has no default auth/cookies,
mounts only the fixed API origin with zero retries, and verifies TLS with no
redirect following. A supplied external provider returns the existing typed
short-lived installation-token declaration; a prefix is not App provenance.

Clone/revalidate one immutable DispatchContract. Validate exact generated
headers, fixed allowlisted URLs and canonical dispatch_body bytes before any
provider or HTTP operation. Return only bounded raw FixedResponse data; existing
run-link JSON/header/status/drift checks and intent burns remain unchanged.
Only response content-type/API-selected headers are relevant; preserve their
duplicates for the existing denial logic, not private cookies or other headers.

Clock/token checks occur at request/body boundaries with a finite observation
window. They are not hard HTTP cancellation, provider cancellation or an invoice
cap. A POST exception/legacy/no-content/malformed response remains UNKNOWN in
the existing durable store, never a lookup/adoption/retry.

No service, listener, token acquisition, mapper, grant store or worker is added.
Privileged callers and external App/policy/clock/ingress/provenance remain
required; a separately allowed new caller request is not authenticated dedupe.
