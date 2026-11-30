## Scope and trust

This unit is a read-only library verifier, not an enrollment service, ceremony
page, issuer, signer, root-pin manager, credential store, grant importer or
listener. It returns evidence for later operator review only. It never emits an
authority enrollment statement, `ApprovalBinding`, grant or counter-store write.

The supported creation format is `fmt: none`. Its authenticator data, flags,
AAGUID, counter and key are **not authenticated** by any attestation signature
and do not prove private-key possession or hardware. Possession of the private
key corresponding to the created COSE key is shown only by the mandatory second
ceremony: a fresh `webauthn.get` assertion signed by that key over a challenge
derived from the exact creation response bytes. UP/UV/BE/BS are authenticator
protocol bits covered by that signature, not proof of a particular person,
device custody or hardware isolation. Configuration values (assignment, human
number, session, clock) are operator assertions, not authenticated facts.

Hardware-attested profiles are recognized only to deny them explicitly: no
reviewed attestation roots exist for this installation, and the verifier does
not weaken such a profile to `none`. Counterless authenticators (signed
confirmation counter `0`) are unsupported, because the authority unit's counter
profile requires a strictly increasing hardware counter.

## Fixed profile

| Item | Value |
|---|---|
| Profile | `fdo-enrollment-es256-uvup-single-device-unattested-v1` |
| Purpose | `fdo-operator-credential-enrollment-v1` |
| Algorithm | ES256 (COSE -7), P-256 EC2, exact 77-byte canonical COSE key |
| Creation | `webauthn.create`, `fmt: none`, empty `attStmt`, flags exactly UP+UV+AT |
| Confirmation | `webauthn.get`, 37-byte authenticator data, flags exactly UP+UV |
| Backup | BE=0 and BS=0 in both; library result must be single-device, not backed up |
| Origin | exactly `https://` + RP ID, a lowercase multi-label DNS name; no port/path |
| Ceremony lifetime | 1..600 seconds; clock uncertainty 0..120 seconds |
| Counter | confirmation counter verified against lower bound 0; must be `> 0` and `>` the unattested creation counter |

## Binding

```text
ceremony_digest       = sha256(canonical ceremony record without nonces)
creation_challenge    = SHA256("FDO/enrollment/creation/v1" 0x00 ceremony_digest 0x00 creation_nonce)
creation_digest       = sha256(exact raw creation response JSON bytes)
confirmation_binding  = canonical {ceremony_digest, creation_challenge,
                                   creation_response_digest, credential_id,
                                   credential_public_key_cose}
confirmation_challenge= SHA256("FDO/enrollment/confirmation/v1" 0x00 confirmation_binding 0x00 confirmation_nonce)
```

The ceremony record contains schema version, profile, purpose, RP ID, origin,
installation, solution, assignment, numeric assigned human, session, user handle,
issue time and expiry. The two 32-byte nonces must differ. A confirmation made
for another creation response, credential, key, session or configuration
therefore fails challenge comparison before signature verification.

## Interfaces

The package base import is standard-library-only and is not re-exported anywhere.

| API | Contract |
|---|---|
| `EnrollmentCeremony` | Frozen exact-typed operator configuration; no JSON loader or defaults. |
| `creation_challenge(ceremony)` | Stdlib-only challenge for the creation options. |
| `confirmation_challenge(ceremony, creation_response)` | Stdlib-only strict structural parse of the creation bytes, then the bound confirmation challenge. Not verification. |
| `verify_enrollment_proof(ceremony, creation_response, confirmation_response, *, now, clock_uncertainty_seconds)` | Pinned-library verification of both responses; returns `EnrollmentProofEvidence` or raises `EnrollmentDenied`. |
| `EnrollmentProofEvidence` | Frozen nonsecret record with canonical `to_json()`, fixed `proven`/`unknown` tuples and `execution_enabled == False`. |

## Input bounds

Raw responses are `bytes` only (creation <= 8192, confirmation <= 4096), strict
UTF-8 JSON without BOM, duplicate keys, floats, `NaN`/`Infinity` or integers,
with exact key sets: `id`, `rawId`, `type`, `response`,
`clientExtensionResults` (must be `{}`). Creation `response` has exactly
`clientDataJSON` and `attestationObject`; confirmation `response` has exactly
`clientDataJSON`, `authenticatorData`, `signature`, `userHandle`. All binary
fields are canonical unpadded base64url. Client data is <= 1024 bytes and
contains `type`, `challenge`, `origin`, optional typed `crossOrigin: false` and
optional Chromium GREASE key `other_keys_can_be_added_here` with exactly the
value `do not compare clientDataJSON against a template. See https://goo.gl/yabPex`
(Chromium `components/webauthn/core/browser/client_data_json.cc` adds it at
random). Any other key, value or `crossOrigin` is denied; client data bytes are
verified as received and never re-serialized, so outer-envelope normalization
by a page must copy them verbatim. The confirmation `userHandle` must be
non-null, so the page uses a discoverable credential (`residentKey: "required"`,
empty `allowCredentials`); real browser/authenticator compatibility is unproved.
Credential IDs are 16..255 bytes, user handles 1..64, signatures 8..72 DER
bytes starting `0x30`. The attestation object (<= 1024 bytes) must match the
exact canonical CBOR map `{"fmt":"none","attStmt":{},"authData":bstr}` with a
minimal length header; authenticator data must contain exactly one attested
credential and the fixed COSE grammar with no extensions or trailing bytes. Only
then are the bounded bytes passed to the library (which uses `cbor2` with
duplicate keys disallowed).

## Errors

`EnrollmentDenied.reason` is one closed value: `enrollment_invalid_ceremony`,
`enrollment_invalid_response`, `enrollment_profile_unsupported`,
`enrollment_expired`, `enrollment_binding_mismatch`, `enrollment_creation_denied`,
`enrollment_confirmation_denied`, `enrollment_counter_denied` or
`enrollment_dependency_unavailable`. Library exceptions and input values are not
chained or echoed.

## Dependencies

The existing `authority` extra pins are checked through package metadata before
the library is imported: webauthn 3.0.1, PyJWT 2.15.1, cryptography 50.0.2,
cbor2 6.3.0, pyOpenSSL 26.4.0, pyasn1 0.6.5, pyasn1-modules 0.4.2, cffi 2.1.1,
pycparser 3.12 (and typing_extensions 4.15.0 below Python 3.13). No dependency
is added or installed. The pins are duplicated rather than imported to avoid
coupling to the separately changing authority package.

## Not provided

No durable challenge store, nonce generation service, replay burn, credential
uniqueness check, counter bootstrap, enrollment-statement signer, root custody,
GitHub/native identity proof, browser/authenticator interaction, network,
listener, CLI or store/import integration. Re-verifying identical inputs gives
identical evidence; it is not consumption.
