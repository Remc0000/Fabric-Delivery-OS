## ADDED Requirements

### Requirement: Exact verified stored input
The optional reader SHALL require original protected store/reference/snapshot
and complete raw historical signed scope/context. It SHALL re-use the unchanged
scope verifier and return private bytes only after exact verified storage UUID,
request, digest, size and contained seal/freeze time bindings.

#### Scenario: Valid signature with wrong storage ID
- **WHEN** a cryptographically valid seal names another local storage UUID
- **THEN** the reader refuses without returning input or creating authority.

### Requirement: Current bounded read observation
The reader SHALL require actual conservative integer clock observations,
exact entry context time and nonexpired object/scope/snapshot at return.
It SHALL re-read protected stored bytes after cryptographic verification.

#### Scenario: Late or changed stored input
- **WHEN** storage drifts, snapshot pins are stale or the return window expires
- **THEN** the reader fails closed without repair, adoption or successful fallback.

### Requirement: No authority or fresh consumption
Output SHALL remain execution-disabled and require re-verification. No upload,
signer, fresh counter consumption, ledger/grant/worker/model/CLI or live
activation SHALL follow from a matching historical signed input.

#### Scenario: Caller supplies constructed verification evidence
- **WHEN** only an evidence DTO or Boolean authenticity declaration is supplied
- **THEN** no signed-input result or execution permission is produced.
