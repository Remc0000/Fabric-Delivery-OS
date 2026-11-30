# External approval authority: bounded verifier unit

**Historical optional route:** on 2026-11-30 the owner removed supplemental
WebAuthn from the required human approval flow. The
[current GitHub-account route](github-human-approval.md) governs new integration.
This library's original signature, counter, enrollment and denial contracts
remain unchanged; they are not prerequisites for that route.

## What is implemented

`fabric_delivery_authority` is an **optional, read-only verification library**.
It verifies actual ES256 JWS and WebAuthn assertion signatures, strict records,
exact private input bytes and a transaction-bound chain against explicitly
supplied current context. It produces digest/time/counter evidence, **not an
execution grant**. Existing core exports, CLIs, observation conversion denials,
broker, coordinator and grant stores are unchanged.

There is no enrollment service, authentication/context loader, signer, issuer,
HTTP listener, CLI, upload/dispatch path, durable challenge/counter store,
importer, admission or execution call. Verification reads installed dependency
metadata; it does not open caller-supplied paths, access installation state,
write files, use a network, or call a model or grant store.

Independent private WebAuthn confirmation **supplements native GitHub approval**.
It does not identify who operated the earlier GitHub credential. Enrollment
authorization is not authenticator presence, custody, enrollment or a root pin.
The implemented assurance profile authenticates root-signed operator statements;
it does not prove witnessed hardware enrollment or historical bypass enforcement.

## Public interfaces

```python
parse_record(kind: str, raw: bytes | str) -> AuthorityRecord
verify_policy(policy_jws: str, context: AuthorityContext) -> AuthorityEvidence
verify_enrollment(
    policy_jws: str, enrollment_jws: str, context: AuthorityContext
) -> AuthorityEvidence
verify_scope(
    bundle: ScopeVerificationBundle, context: AuthorityContext
) -> AuthorityEvidence
verify_authority(
    bundle: AuthorityVerificationBundle, context: AuthorityContext
) -> AuthorityEvidence
```

All verification functions require the same complete current context. These
are not bootstrap, signing or enrollment APIs. `parse_record` only validates and
canonicalizes the named fixed grammar; parsing is not authentication.

Constructors have exactly these fields:

| Type | Fields |
|---|---|
| `AuthorityKeyPin` | `purpose, key_version, issuer, audience, spki` |
| `ScopeVerificationBundle` | `policy_jws, enrollment_jws, input_seal_jws, scope_evidence, input_bytes` |
| `AuthorityVerificationBundle` | `scope, authority_jws, assurance_jws, observer_jws` |
| `AuthorityRecord` | `kind, canonical_bytes`; derived `digest`; no verification flag |
| `AuthorityEvidence` | `kind, record_digest, policy_digest, enrollment_digest, input_digest, request_id, snapshot_digest, verified_at, expires_at, new_sign_count, decision` |

`spki` is bounded canonical public DER, never private key material. Envelopes
are original compact JWS strings; other records and exact input are bytes.
Evidence's nullable `decision` is `approve` or `reject` only for authority
evidence, otherwise `None`. A correctly signed rejection is valid **rejection
evidence**, never permission. `execution_enabled` is always false,
`requires_reverification` always true, and `to_approval_binding()` always raises
`authority_execution_unsupported`. `to_json()` contains only private nonsecret
references, counters, times and fixed blockers; do not publish installation
correlation identifiers or treat those receipts as portable authority.

Neither a constructed dataclass nor its serialized receipt is a security
boundary. A future importer must independently verify original signatures,
records and exact input again against its **own authenticated fresh context**;
it must not accept an evidence object or `verified=True` from a caller.

`AuthorityDenied.reason` is a sanitized closed code with prefix `authority_`:
`invalid_record, invalid_context, dependency_unavailable, signature_invalid,
pin_mismatch, binding_mismatch, expired, replayed, assurance_missing,
webauthn_denied, counter_denied, execution_unsupported`. Denials do not echo
private fields or underlying library/transport exception details.

### Exact `AuthorityContext` fields and acquisition obligations

All fields are mandatory. There is no JSON loader, environment-default context
or callback that can substitute for authenticated installation state.

| Fields | Required authoritative source outside this unit |
|---|---|
| `keys` | Four independently installed purpose-separated public pins, with issuer/audience/key version; not record-provided keys |
| `now, snapshot_created_at, snapshot_expires_at, clock_uncertainty_seconds` | Reviewed host clock and coherent fresh snapshot; maximum five-second snapshot and uncertainty bounds |
| `current_policy_digest, policy_epoch` | Current accepted root-signed authority policy and revocation epoch |
| `current_enrollment_digest, enrollment_epoch` | Current accepted enrollment and revocation epoch |
| `registry_request, run_link` | Exact immutable request and authenticated dispatch/run/gate association |
| `budget_reference, acceptance_refs` | Current accepted private authorization/price-card/dispatch references and explicit semantics/software acceptance |
| `scope_challenge` | Original issued scope challenge, including session/nonce and original state, for historical verification |
| `execution_challenge` | Exact current issued unused execution challenge, independently loaded from durable state |
| `prior_scope_sign_count, current_sign_count` | Historical pre-scope count and current credential counter |
| `native_reviewer_id` | Independently verified enrolled reviewer association, not a `User` label |
| `operator_enrollment_digest, enrollment_ceremony_digest, operator_assertion_evidence_digest` | Accepted operator enrollment/ceremony/assertion references; a digest alone does not reverify their underlying evidence |
| `assurance_record_digest, observer_receipt_digest` | Exact accepted signed operator/observer records; receipt digest binds every field, including App provenance reference |
| `verifier_snapshot_digest, dependency_snapshot_digest` | Current accepted observer verifier and dependency profiles |
| `native_evidence_digest, oidc_evidence_digest, joined_observation_digest` | Original independently verified native/workload/join evidence; not the composite consent digest |
| `token_digest, token_id_digest` | Exact observed workload token references |
| `joined_observation_expires_at, oidc_issued_at, oidc_expires_at` | Actual verified join/token lifetime, not timestamps inferred from digest strings |
| `authority_not_after` | Current independently installed absolute authority stop boundary |
| `used_ids` | Authority-domain terminal/replay/revocation snapshot, a bounded `frozenset`; not the broker's already-recorded observation token-use table |

The context loader must authenticate the existing native/OIDC policy records,
compare their actual lifetime constraints to the signed authority policy, and
derive the above ceilings without weakening them. This unit cannot recover
discarded JWTs, dispatch responses, historical platform configuration or
operator ceremony evidence from digests.

Verification rejects revoked root SPKI, policy/enrollment IDs or digests,
scope/seal/evidence IDs or digests, and burned authority transaction IDs.
Historical scope challenge use is not a new ceremony: a previously completed
scope is reverified within its original challenge window. There is no durable
burn here. Two read-only calls against the identical unused snapshot can both
succeed; a changed counter, epoch, binding or terminal snapshot can deny.

## Fixed wire contract

The exhaustive field/type grammar is `src/fabric_delivery_authority/_schemas.py`
(`SCHEMAS`), enforced by `_records.py`; it is not caller-supplied JSON Schema.
Its named records are:

`acceptance_refs, assurance_versions, public_key_pin, transport_pin, policy,
enrollment, manifest, issue, registry_request, budget, scope_payload,
input_seal, assertion, challenge, scope_evidence, run_link, consent, authority,
assurance, observer, client_data`.

Every object has exact keys. Only client data's `crossOrigin` can be omitted;
when present it must be the Boolean false. Duplicate keys, unknown fields,
booleans as integers, floats/nonfinite values, invalid UTF-8, BOMs, unsupported
versions and malformed/oversized records deny. Limits include 262,144 JSON
bytes, 24 schema nesting levels and 4,096 schema nodes. Base64url is unpadded
and must round-trip canonically. Identifiers use the existing SHA-256 format and
canonical UUID4; arrays reject duplicates. Canonical JSON is the core's compact
sorted-key ASCII-escaped JSON, **not RFC8785**.

The signed envelope has exactly:

```text
schema_version: 1
kind: one of the six signed kinds below
issuer: the independently pinned exact issuer
audience: the independently pinned exact audience
created_at: integer Unix seconds, exact record timestamp below
expires_at: integer Unix seconds, exactly record.expires_at
record: the exact kind-specific record
```

Payload and header must be canonical JSON. Protected header is exactly
`{"alg":"ES256","kid":<pinned version>,"typ":<fixed type>}`. No embedded JWK,
key URL, symmetric algorithm, algorithm negotiation or unsigned token is
accepted. Four different canonical P-256 SPKIs are mandatory:

| Kind | Pin purpose | Fixed `typ` | Exact `created_at` field |
|---|---|---|---|
| `policy` | `policy_root` | `fdo-authority-policy+jws` | `valid_from` |
| `enrollment` | `enrollment_root` | `fdo-enrollment+jws` | `created_at` |
| `input_seal` | `authority_issuer` | `fdo-private-input+jws` | `created_at` |
| `authority` | `authority_issuer` | `fdo-native-authority+jws` | `confirmation_committed_at` |
| `assurance` | `policy_root` | `fdo-operator-assurance+jws` | `reviewed_at` |
| `observer` | `observer_verification` | `fdo-workload-observation+jws` | `verified_at` |

The policy binds installation/solution, admission/separation/native/OIDC policy
digests, exact budget and acceptance references, four key pins, three
purpose-separated transport pins, RP/origin and finite operational limits.
Transport pins are validated declarations, not implemented/authenticated
transport. The selected first-unit profile is analysis-only, private issue,
exact effects `model:invoke` and `private:result`, first run attempt and direct
dispatch association with API version `2026-03-10`. No dispatcher is implemented.

Exact supported assurance versions are:

- `native_and_independent_private_confirmation_v1`
- `operator_configuration_review_not_platform_attestation_v1`
- `operator_witnessed_dedicated_key_v1`

Enrollment requires `credential_assurance=operator_witnessed_dedicated_key`,
the root-signed ceremony reference, exact current epoch/reviewer/RP/origin,
both `scope_author` and `execution_approver`, and no operator-role overlap for
that credential. Reviewer, root/issuer/observer and transport keys cannot reuse
the same public key; operator enrollment must differ from reviewer enrollment.
`attestation_evidence_digest` must be null in this unit:
manufacturer-attestation registration verification is **unsupported**, not
silently replaced with an unverified attestation claim.

The bound chain is:

1. Full existing request manifest/private issue and exact prompt-byte digest.
2. Scope payload, actual assertion and original issued scope challenge,
   enrollment/policy/separation/budget/acceptance references.
3. Issuer-signed input seal containing exact scope/evidence/registry/input
   digests, byte count, immutable-object reference and UTF-8 media type.
4. Exact dispatch/run/attempt/gate/workflow/commit/ref and original joined
   native/OIDC observation, receipt/provenance and current-policy references.
5. Full approve/reject consent containing all preceding transaction bindings.
6. Independent exact consent assertion and issuer-signed authority package,
   root-signed operator assurance and observer-signed verification receipt.

Actual immutable upload, private channel authentication, request registration
and input-file freezing are separate integrations. Storage-object IDs and
transport-pin declarations alone prove none of those operations.

### WebAuthn and expiry

The challenge is the SHA-256 bytes of:

```text
ASCII(domain) || NUL || nonce[32] || NUL || canonical(payload)
```

Domains are exactly `FDO/scope/v1` and `FDO/consent/v1`. The issued challenge
record also binds payload digest, session digest, enrollment, ID and lifetime.
A current-context challenge, not assertion-provided metadata, is required.

The actual reviewed WebAuthn verifier checks the original authenticator data
plus SHA-256 of the **original raw** client JSON. The pre-parser rejects
duplicate/unknown client fields, true or non-Boolean `crossOrigin`, token
binding and extension results. It permits only the fixed 77-byte canonical
EC2 ES256/P-256 COSE public-key encoding before calling the library decoder;
no nested, indefinite, duplicate or oversized CBOR reaches it. Public curve
points are validated by cryptography.

Authenticator data is exactly 37 bytes, permits only signed UP/UV flags and
requires both; backed-up/multi-device/extension/attested-data profiles are
unsupported. Credential ID, userHandle, RP hash, HTTPS origin, `webauthn.get`,
challenge, ES256 signature and strictly increasing counter are checked.
This authenticates an assertion by the enrolled credential under accepted
client/enrollment assumptions, not biological identity, reading the UI or
custody of a real hardware device.

Challenge lifetime is at most 120 seconds; confirmation-to-import lifetime at
most 60. Authority expiry is bounded by request, policy, enrollment, scope,
seal, consent, run, assurance, observer, budget, current execution challenge,
actual join/token expiry, native dispatch-age limit, OIDC issued-age limit,
confirmation lifetime and absolute stop boundary. First-unit policy age caps
are 3,600 native seconds and 600 OIDC seconds; existing policy/join ceilings
must remain independently stricter where applicable.

Creation/expiry are not fabricated native click timestamps. All current-time
windows contain the full accepted clock-uncertainty interval; ambiguous clock
edges fail closed. Evidence expiry is additionally capped by the fresh snapshot
and reduced by uncertainty. This still never authorizes execution.

## Dependencies and reproducible evidence

The SDK-free base remains dependency-free. Only the `authority` extra adds:

| Distribution/version | Reviewed wheel SHA-256 (Windows AMD64 Python 3.13 run) |
|---|---|
| webauthn 3.0.1 | `9927b2f530773bd1d7f8194cd643a2e634a20995ea31f2d8f7a3e70b11c93e31` |
| PyJWT 2.15.1 | `42d59d631f7768a1028a64c7ff581a9bf7519804daf91fc5b6c56e30eec5e193` |
| cryptography 50.0.2 | `7afa5a6602a9f29af1f3a2965f831bae7c9d5d597b7cbb716d41ab3b7d89879c` |
| cbor2 6.3.0 | `83511f59935b304169ef4c7b6a5ff36ef56514b72c6c6ec650aec4879e24f29a` |
| pyOpenSSL 26.4.0 | `f0eb0cb2d581d3ad2b9c489468485e7f2ab6727d08401bcf9d824c3caddf3c1c` |
| pyasn1 0.6.5 | `4017b0fce125096b8573b39c989fdb1a4b19cf761e683398184550fea0e66587` |
| pyasn1-modules 0.4.2 | `29253a9207ce32b64c3ac6600edc75368f98473906e8fd1043bd6b5b1de2c14a` |
| cffi 2.1.1 | `1aa5645c30469b09530c4ebca77ebf8f17618293c58f8549cb1a543a50236e7d` |
| pycparser 3.12 | `a076f3f489b39b43ed13563a1dafe42447445bec2e294154ec5c57fcdda4c85e` |

For Python below 3.13, `typing_extensions==4.15.0` is conditionally pinned.
Its protected-index wheel hash is
`f0fa19c6845758ab08074a0cfa8b7aecb71c999ca73d62883bc25cc018c4e548`;
that wheel was not needed/installed in this Python 3.13 run. Other Python/OS
wheel combinations are not claimed tested.

Artifacts were obtained only through
`https://packagefeedproxy.microsoft.io/pypi/simple/`, its selected protected
backend and bounded signed artifact redirects. Hashes and dependency metadata
were checked before installation into a disposable D: environment using local
wheel paths with `--no-index --no-deps`; `pip check` passed. Do not fall back to
a public feed, execute sdists or log signed download query URLs. Matching
installed distribution versions is checked on each explicit verification;
versions/hashes do not constitute publisher attestation or full supply-chain
proof. Runtime file integrity and the authenticated loader remain independently
reviewed installation prerequisites, not claims made by a version check.

Reviewed references:

- [py_webauthn authentication API](https://duo-labs.github.io/py_webauthn/authentication.html)
- [Actual upstream authentication verifier](https://github.com/duo-labs/py_webauthn/blob/master/webauthn/authentication/verify_authentication_response.py)
  (reviewed downloaded verifier source SHA-256:
  `b087274473e97db241fee2d0b2f65098899cb526cc5ce7c7257f4d4930e304fe`)
- [PyJWT API](https://pyjwt.readthedocs.io/en/stable/api.html);
  downloaded `jwt/api_jws.py` fixed-algorithm raw-payload verification reviewed
- [Cryptography EC API](https://cryptography.io/en/latest/hazmat/primitives/asymmetric/ec/)
- [WebAuthn specification](https://www.w3.org/TR/webauthn-3/)
- [GitHub OIDC claims](https://docs.github.com/en/actions/reference/security/oidc)
- [GitHub workflow-dispatch REST API](https://docs.github.com/en/rest/actions/workflows#create-a-workflow-dispatch-event)
- [GitHub deployment environments and administrative bypass](https://docs.github.com/en/actions/reference/workflows-and-actions/deployments-and-environments)

Tests use ephemeral in-memory synthetic signing/credential keys, not enrolled
humans or real state. Actual signed positives and negative signature/key/issuer/
audience/algorithm, raw-byte, JSON/CBOR, input/actor/request/run/gate/policy/
budget, UP/UV/ownership/counter, replay/revocation/expiry and dependency cases
are in `tests/test_authority_verifier.py`. A missing optional crypto extra
produces explicit skips, **not cryptographic proof**. The focused protected-feed
Python 3.13 run exercises the actual extra with no skips.

Final bounded evidence: **24 focused tests passed, zero skips**; `pip check`
passed. **53 unchanged native/OIDC regressions passed, zero skips** in the
existing approved runtime, under guards proving no live socket, freeze,
authorize, enqueue or model invocation during those tests. Strict OpenSpec
validation, owned-file whitespace/AST checks and all nine guide wheel-hash
comparisons passed. These counts are software tests, not human ceremonies.

## Stop boundary and later acceptance

This is software ready for human review, not a deployed approval system.
Subsequent work requires separately accepted:

1. Authentic root installation and real supervised enrollment/custody evidence,
   explicit native-plus-private consent semantics and operator-assurance limits.
2. Authenticated private ingress/immutable storage, native dispatch/observer
   credential and role isolation, current-context acquisition and reviewed
   App/federation provenance.
3. Durable cancellation/revocation/replay/counter transaction and independent
   importer verification before existing coordinator/grant integration.

The importer must deny rejection, cancellation, expiry, ambiguity and uncertain
recovery; it must preserve the **original joined-observation digest** in the
legacy approval binding, never replace it with a composite consent digest.
No real grant, enrollment, ledger write, cloud processing, deployment,
commit/push/PR/merge or core conversion change is part of this unit.
