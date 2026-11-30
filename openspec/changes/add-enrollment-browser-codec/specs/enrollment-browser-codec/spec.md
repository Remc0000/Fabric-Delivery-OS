## ADDED Requirements

### Requirement: Normalize only outer credential transport
The codec SHALL emit the enrollment verifier's closed creation or confirmation
JSON shape while preserving all opaque response-buffer bytes exactly.

#### Scenario: Browser metadata surrounds signed data
- **WHEN** a credential includes attachment, transport or public-key metadata
- **THEN** only outer unsupported fields are omitted
- **AND** decoded clientDataJSON, attestation, authenticator data and signature bytes remain unchanged

### Requirement: Fail unsupported selected-profile inputs explicitly
The codec SHALL reject mismatched credential IDs, nonempty extensions,
unsupported byte bounds and absent confirmation user handles.

#### Scenario: Non-discoverable handle is absent
- **WHEN** confirmation has a null userHandle
- **THEN** serialization throws before producing a transport record

### Requirement: Serialization conveys no verification authority
The codec SHALL initiate no ceremony, network call, enrollment or grant and
SHALL NOT authenticate opaque client data or claim hardware/key custody.

#### Scenario: A structurally valid record is serialized
- **WHEN** the caller obtains serialized JSON
- **THEN** independent configured server verification and human/identity gates remain mandatory
