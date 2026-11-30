## Why

The optional authority unit verifies a root-signed enrollment statement that
declares a COSE credential key and an `initial_sign_count`, but nothing verifies
that the declared key and counter came from an actual registration ceremony.
An unattested (`fmt: none`) creation response does not authenticate its
authenticator data, does not prove private-key possession and cannot provide a
trusted initial counter. The human authorized building and testing a bounded,
read-only verifier for an enrollment registration plus a mandatory fresh signed
confirmation, while genuine human, key custody, root and approval evidence
remain required separately.

## What Changes

- Add `fabric_delivery_enrollment`, a new optional, SDK-free-at-import package.
  It is not imported or exported by core, authority, state, control or CLIs.
- Verify one exact operator-configured ceremony: a raw `webauthn.create`
  response with `fmt: none` and a separate fresh `webauthn.get` confirmation
  signed by the newly registered ES256 key, using the reviewed pinned
  `webauthn` 3.0.1 `verify_registration_response` and
  `verify_authentication_response`.
- Domain-separate creation and confirmation challenges and bind the
  confirmation challenge to the exact raw creation response digest, credential
  ID, COSE key and configured RP/origin/installation/solution/assignment/human/
  session/user-handle/purpose/profile/expiry.
- Bound raw JSON, base64url, CBOR attestation object, authenticator data,
  credential ID, COSE key and signature sizes with exact grammars before any
  library decoder; refuse duplicates, non-finite or float numbers, unknown keys,
  non-canonical encodings and wrong primitive types.
- Return only canonical read-only evidence: credential ID, COSE key, SPKI
  digest, the **verified signed confirmation counter** `n > 0` (lower bound 0
  for a new, unregistered credential), the separately labelled *unattested*
  creation counter and explicit proven/unknown assurance boundaries.
- Fail closed for any hardware-attested profile (no reviewed roots are
  configured) and for counterless (`n = 0`) authenticators.

## Capabilities

### New Capabilities

- `enrollment-proof-verification`: bounded read-only verification of one
  unattested registration and its fresh key-possession confirmation.

### Modified Capabilities

None. The authority enrollment schema/APIs, fresh-scope work, state, broker,
coordinator, core, CLIs, `pyproject.toml`, README and AGENTS are unchanged.

## Impact

Owned files: `src/fabric_delivery_enrollment/`, `tests/test_enrollment_verifier.py`,
`docs/enrollment-proof-verification.md` and this change. Reuses the existing
pinned `authority` extra environment; no new dependency, install, network,
listener, store, signer, grant, enrollment statement, root pin, cloud or
credential operation. Evidence is a candidate input for a later reviewed
operator/store gate only, never automatic counter initialization.
