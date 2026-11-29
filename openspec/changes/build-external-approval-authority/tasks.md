## 1. Bounded design

- [x] 1.1 Define isolated read-only unit, trust limits and non-grant APIs.
- [x] 1.2 Finalize exact fields/interfaces and protected dependency pins.

## 2. Implementation

- [x] 2.1 Implement strict versioned JSON/CBOR/schema boundaries.
- [x] 2.2 Implement root-pinned JWS and actual WebAuthn verification.
- [x] 2.3 Bind policy/enrollment/scope/input/consent/native context and freshness.
- [x] 2.4 Return execution-disabled evidence with no authority conversion.

## 3. Verification and handoff

- [x] 3.1 Actual signed synthetic positives and substantive negative cases pass.
- [x] 3.2 Confirm no network/model/grant operations or legacy import/CLI changes.
- [x] 3.3 Run focused tests, strict OpenSpec validation and owned diff checks.
- [x] 3.4 Publish bounded guide and test evidence without private values.

Evidence: 24 new focused tests passed with zero skips in the protected-feed
Python 3.13 authority environment; dependency consistency check passed.
53 unchanged native/OIDC regression tests passed with zero skips in the existing
approved runtime, under guards asserting zero live socket, freeze, authorize,
enqueue or model calls. Strict change validation passed; owned whitespace/AST
and all nine documented downloaded wheel hashes checked. No live enrollment,
authority issuance, grant import, cloud operation, commit or publication.

## 4. Separate later gates

- [ ] 4.1 Human software review/acceptance of this unit.
- [ ] 4.2 Actual supervised enrollment, authenticated current-context loading and durable replay service.
- [ ] 4.3 Separately approved ingress/dispatch/importer and live integration.
