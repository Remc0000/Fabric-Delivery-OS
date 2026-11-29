## Why

Separate opaque-buffer Node tests and hand-serialized Python signature tests do
not establish interoperability between the actual example serializers and the
configured enrollment verifier.

## What Changes

Add bounded synthetic cross-language regression tests, using installed Node and
existing ephemeral P-256 fixtures, plus a private runnable proof harness. No
production source, existing contracts or dependencies change.

## Capabilities

### New Capabilities
- `enrollment-browser-crypto-transport`: synthetic serializer/verifier interoperability.

### Modified Capabilities

None.

## Impact

One new test module and optional explanatory documentation. No navigator,
listener, cloud, real credential, model, grant or dispatch operation. Human
implementation review and live acceptance remain separate.
