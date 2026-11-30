## ADDED Requirements

### Requirement: Exact bounded private byte creation
The optional trusted-host store SHALL validate explicit canonical request/
digest/time bounds and exact non-BOM UTF-8 input up to 65536 bytes, generate a
canonical storage UUID and persist one immutable BLOB/reference per request
in a separate guarded input-only store in a fixed-D directory. It SHALL reuse
existing host path and reviewed state transaction/quarantine helpers.

#### Scenario: Repeated or uncertain creation
- **WHEN** a request already exists or a commit/guard outcome is uncertain
- **THEN** no adoption, replacement, deletion, retry, new authority or successful fallback occurs.

### Requirement: Exact read revalidation
Reads SHALL require the explicit expected reference, bounded BLOB/record reads,
exact independently retained schema/store/database/guard identities and healthy
quarantine state plus the last-successful metadata/time snapshot pin.
Failed final guard clear/late return SHALL NOT publish an updated snapshot;
unknown committed rows SHALL fail reopen/read with the original pin.
They SHALL revalidate exact canonical
metadata/bytes/digests/time and reject drift, aliases, duplicate/unknown fields,
partial files and expired or backward-clock observations.

#### Scenario: Mutated private object
- **WHEN** stored bytes or reference metadata differ from the outside expected reference
- **THEN** the store refuses without returning input or clearing its existing burn.

### Requirement: No authenticated scope or grant conversion
References and inspection SHALL be execution-disabled and SHALL NOT establish
human scope, root/input-seal signatures, policy acceptance, IAM, isolation or
worker readiness. No network, SDK/model, ledger, projection or existing API
change SHALL follow from private storage.

#### Scenario: Object matches an unsigned seal prototype
- **WHEN** storage ID/digest/size match a supplied unsigned input-seal record
- **THEN** only local byte consistency exists and authentic scope/seal/live gates remain.
