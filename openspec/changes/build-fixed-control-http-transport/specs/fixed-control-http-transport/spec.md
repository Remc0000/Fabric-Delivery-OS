## ADDED Requirements

### Requirement: Explicit fixed-contract privileged transport
The optional transport SHALL accept only one revalidated DispatchContract,
existing exact FixedRequest objects, generated header tuples and fixed required
metadata/known-run routes or the canonical one-opaque-input dispatch body.
It SHALL deny other origins, routes, methods, queries, headers and bodies before
calling the external token provider or HTTP session.

#### Scenario: Caller supplies arbitrary routing or private input
- **WHEN** a request differs from the exact contract route/header/body allowlist
- **THEN** a closed transport error occurs before credential/HTTP effects.

### Requirement: No ambient credentials or retry path
The transport SHALL use only a supplied external typed installation-token
provider, verified fixed-origin HTTPS and zero retries, with no redirects,
ambient auth/proxy/netrc/cookie fallback or acquisition/listener/grant behavior.

#### Scenario: Transport encounters a redirect or failing POST
- **WHEN** GitHub returns a redirect or POST transport fails
- **THEN** no other origin/retry is followed and existing run-link terminal
  uncertainty semantics remain intact.

### Requirement: Bounded private raw responses
The transport SHALL bound credential/body/header sizes and conservative
request/token/clock observation windows, return the existing FixedResponse,
preserve relevant duplicate headers, and surface private-value-free failures.
It SHALL NOT claim hard cancellation, authenticated App/admission/human scope,
live authority or activation.

#### Scenario: Response exceeds bounds or time becomes uncertain
- **WHEN** a response/token/clock observation exceeds the supported limits
- **THEN** the transport fails closed; a dispatched POST remains an uncertain
  burned existing attempt, without lookup, repair, adoption or grant conversion.
