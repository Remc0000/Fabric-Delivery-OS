## Why

Browser credential JSON contains outer metadata that the bounded enrollment
verifier does not accept. Signed inner response buffers must never be stripped
or reserialized to normalize that metadata.

## What Changes

Provide pure browser-compatible serialization helpers and focused Node tests.
They emit only the verifier's closed transport shape and preserve buffer bytes.
They invoke no browser ceremony, network, verifier, enrollment or authority.

## Capabilities

### New Capabilities
- `enrollment-browser-codec`: normalize outer credential transport only.

### Modified Capabilities

None.

## Impact

Two example exports, no dependencies or runtime entry point. This codec
authenticates nothing; the configured server verifier remains mandatory.
