# Enrollment browser transport

The pure helpers in [enrollment-client.mjs](../examples/enrollment-client.mjs)
convert browser credential objects to the closed transport shape of the
[read-only enrollment verifier](enrollment-proof-verification.md). They call no
browser API or server, authenticate nothing and issue no enrollment or grant.

```js
import { serializeCreation, serializeConfirmation } from './enrollment-client.mjs';

const creationJson = serializeCreation(creationCredential);
// Retain these exact UTF-8 bytes before requesting the server's bound challenge.
const confirmationJson = serializeConfirmation(confirmationCredential);
```

Supply credential objects only after an explicitly initiated ceremony on a
reviewed secure operator origin. The operator must use the verifier's selected
discoverable, user-verified, extension-free profile. Obtain fresh challenges
from the trusted service; these helpers generate or authenticate none.

Outer browser metadata such as attachment, transports and public-key helper
fields is omitted. Signed clientDataJSON, authenticator data, attestation,
signature and user-handle buffers are copied verbatim into unpadded base64url.
No inner JSON is parsed, stripped or reserialized. Preserve `creationJson`
verbatim: regenerating equivalent JSON after the server binds its digest is
not permitted.

Extensions, mismatched IDs, unsupported bounds and missing confirmation handles
throw explicitly. Structural serialization does not validate origin, flags,
CBOR, signatures, counter state, hardware, custody or identity; the configured
server verifier must independently perform those checks. Three focused Node
tests cover byte preservation and rejection. Real operator/browser/hardware
acceptance remains unproved.
