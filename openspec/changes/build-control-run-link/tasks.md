## 1. Specification and documentation

- [x] 1.1 Write proposal, design, requirements and the operator guide before implementation.
- [x] 1.2 Re-check the official `2026-03-10` dispatch and workflow-run REST documentation.

## 2. Software implementation

- [x] 2.1 Add the optional standard-library package with typed contract/request/records and closed reasons.
- [x] 2.2 Implement fixed request building, strict response parsing and fixed-path metadata checks.
- [x] 2.3 Implement exclusive fsynced intent, run claim and terminal receipts with no retry/adoption.
- [x] 2.4 Implement read-only known-run verification and lazy `RegisteredControlRun` projection.

## 3. Synthetic verification

- [x] 3.1 Add offline tests for protocol, response, URL, timeout, mismatch, replay, race and crash boundaries.
- [x] 3.2 Verify import isolation and that existing core tests are unaffected.

## 4. Not in scope (remains blocked)

- [ ] 4.1 Authenticated admission/request-source interface (separate unit).
- [ ] 4.2 Reviewed authenticated GitHub App installation transport and key custody.
- [ ] 4.3 Live dispatch, broker registration and any grant, under separate approval.
