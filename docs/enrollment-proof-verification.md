# Enrollment proof verification (read-only)

`fabric_delivery_enrollment` is a separate optional package that verifies one
operator-configured WebAuthn registration (`webauthn.create`) together with a
**mandatory fresh confirmation** (`webauthn.get`) signed by the newly created
key. It returns read-only evidence for later human/operator review. It is not
an enrollment service, enrollment statement, root pin, signer, grant, broker,
store or importer, and nothing imports it automatically.

Specification: `openspec/changes/build-enrollment-proof-verification`.

## Why two ceremonies

The authority unit's signed enrollment declares a COSE key and an initial
counter, but nothing captured them from an actual ceremony. A `fmt: none`
creation response is **unattested**: its flags, AAGUID, counter and key are not
signed by anything, and it proves neither private-key possession nor hardware.
The second ceremony is a normal assertion whose challenge is derived from the
exact raw creation response bytes, credential ID, COSE key, ceremony
configuration and a distinct nonce. Its signature verified with the created key
is the only key-possession evidence this unit provides.

## Supported profile

Only `fdo-enrollment-es256-uvup-single-device-unattested-v1` with purpose
`fdo-operator-credential-enrollment-v1`:

- ES256 / P-256 only, fixed 77-byte canonical COSE key; exact RP ID and
  `https://<rp_id>` origin.
- Creation: `fmt: none`, empty `attStmt`, flags exactly UP+UV+AT, no extensions.
- Confirmation: 37-byte authenticator data, flags exactly UP+UV, BE=0, BS=0,
  matching user handle, credential ID and signature by the created key.
- Signed confirmation counter `n` verified against lower bound `0`; `n` must be
  `> 0` and greater than the unattested creation counter. Counterless (`n = 0`)
  authenticators are unsupported.
- Hardware-attested profiles are denied (`enrollment_profile_unsupported`): no
  reviewed attestation roots exist, and the profile is never weakened.

The pinned `webauthn` 3.0.1 `verify_registration_response` and
`verify_authentication_response` perform the protocol checks after this unit's
stricter stdlib grammar/size checks. Dependencies are those of the existing
`authority` extra; their exact versions are checked before import.

## Usage outline

```python
from fabric_delivery_enrollment import (
    EnrollmentCeremony, SUPPORTED_PROFILE, ENROLLMENT_PURPOSE,
    creation_challenge, confirmation_challenge, verify_enrollment_proof,
)

ceremony = EnrollmentCeremony(
    profile=SUPPORTED_PROFILE, purpose=ENROLLMENT_PURPOSE,
    rp_id="example.invalid", origin="https://example.invalid",
    installation_id="inst-1", solution_id="sol-1", assignment_id="assign-1",
    assigned_human_id=1001, session_id="session-1", user_handle=b"user-handle",
    issued_at=t0, expires_at=t0 + 300,
    creation_nonce=secrets.token_bytes(32), confirmation_nonce=secrets.token_bytes(32),
)
# 1. Use creation_challenge(ceremony) in the create() options; keep the exact
#    returned JSON bytes. Only the *outer* envelope may be normalized to the
#    minimal shape (id, rawId, type, response {clientDataJSON,
#    attestationObject}, clientExtensionResults {}), copying every base64url
#    value verbatim; clientDataJSON is never decoded, stripped or re-serialized.
# 2. Use confirmation_challenge(ceremony, creation_bytes) in a get() with
#    userVerification "required", no extensions and allowCredentials empty or
#    omitted (discoverable selection) so a non-null userHandle is returned.
evidence = verify_enrollment_proof(
    ceremony, creation_bytes, confirmation_bytes, now=now, clock_uncertainty_seconds=30,
)
print(evidence.to_json())
```

`to_json()` contains the credential ID, COSE key, SPKI digest, ceremony and
response digests, the configured bindings, `unattested_creation_sign_count`,
`verified_confirmation_sign_count`, `confirmation_counter_lower_bound: 0`, fixed
`proven` and `unknown` lists, `execution_enabled: false` and
`enrollment_statement: false`.

## What the evidence does **not** prove

- Hardware model, key custody, non-exportability or hardware isolation.
- Who the human is, that the configured assignment/session/numeric ID is
  authentic, or that a native click came from that person. UP/UV are signed
  protocol bits, not person custody.
- Browser honesty about origin, or that configuration, nonces and clock were
  fresh and authentic (they are operator inputs).
- Credential uniqueness, global counter state or counter bootstrap. `n` is
  *candidate* evidence for a later reviewed store gate, never an automatic
  initial or current counter; the creation counter is never trusted.
- An enrollment statement, root pin or root custody. Re-verifying the same
  inputs returns the same evidence; it is not a durable burn.

## Operational limits

Strict JSON: `bytes` only, creation <= 8192 and confirmation <= 4096 bytes,
no BOM, duplicates, numbers or unknown keys; client data <= 1024 bytes with
`type`, `challenge`, `origin`, optional typed `crossOrigin: false` and optional
Chromium GREASE key `other_keys_can_be_added_here` whose value must be exactly
`do not compare clientDataJSON against a template. See https://goo.gl/yabPex`
(Chromium `client_data_json.cc` adds it to roughly 20% of responses). Any other
client-data key (including `topOrigin`, `tokenBinding` or a different GREASE
value) or `crossOrigin` other than `false` is denied. Client data bytes are
signed and digested exactly as received; never strip or re-serialize them.
Ceremony lifetime <= 600 s; clock uncertainty <= 120 s; expiry is evaluated
conservatively (`now + uncertainty < expires_at`).

## Browser ceremony shape (compatibility unproved)

- `navigator.credentials.create`: `pubKeyCredParams` ES256 (`-7`) only,
  `attestation: "none"`, `authenticatorSelection.residentKey: "required"`,
  `userVerification: "required"`, no extensions.
- `navigator.credentials.get`: the confirmation challenge,
  `userVerification: "required"`, no extensions, `allowCredentials` empty or
  omitted so the discoverable credential returns a non-null `userHandle`
  (WebAuthn allows null; this profile denies it).
- Outer envelope normalization: a page may drop outer fields such as
  `authenticatorAttachment`, `response.transports`, `response.publicKey`,
  `response.publicKeyAlgorithm` and `response.authenticatorData` (creation) and
  must copy `id`, `rawId`, `clientDataJSON`, `attestationObject`,
  `authenticatorData`, `signature` and `userHandle` verbatim.
- These options do not guarantee the strict flags (UV, single-device,
  not backed up, no extension data, non-zero counter); authenticators or
  platform defaults (for example credProtect or synced passkeys) can still be
  denied. Real browser/authenticator compatibility is not tested here.

Tests (`tests/test_enrollment_verifier.py`) use ephemeral in-memory P-256 keys,
synthetic `example.invalid` responses and no authenticator, browser, network or
store. Missing optional dependencies skip the cryptographic class visibly; a
skip is never proof.
