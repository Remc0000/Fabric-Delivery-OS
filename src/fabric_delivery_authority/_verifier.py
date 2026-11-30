"""Read-only crypto verification against an externally authenticated snapshot.

No signer, context loader, replay store, transport, grant, importer or worker is
implemented. Pinned roots and authentic current state remain host prerequisites.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, fields, replace
import hashlib
from importlib.metadata import version
import re
import sys
from urllib.parse import urlsplit

from ._records import (
    AuthorityDenied, MAX_JSON_BYTES, _b64, _bytes, _canonical_bytes, _data, _hash, _json,
)
from ._schemas import B64, DIGEST, ID, SCHEMAS, TEXT, TIME, validate


_PINS = {
    "webauthn": "3.0.1", "PyJWT": "2.15.1", "cryptography": "50.0.2",
    "cbor2": "6.3.0", "pyOpenSSL": "26.4.0", "pyasn1": "0.6.5",
    "pyasn1-modules": "0.4.2", "cffi": "2.1.1", "pycparser": "3.12",
}
_SIGNED = {
    "policy": ("policy_root", "fdo-authority-policy+jws"),
    "enrollment": ("enrollment_root", "fdo-enrollment+jws"),
    "input_seal": ("authority_issuer", "fdo-private-input+jws"),
    "authority": ("authority_issuer", "fdo-native-authority+jws"),
    "assurance": ("policy_root", "fdo-operator-assurance+jws"),
    "observer": ("observer_verification", "fdo-workload-observation+jws"),
}
_BLOCKERS = (
    "current_snapshot_authentication_external",
    "actual_enrollment_custody_not_proven",
    "native_human_click_origin_not_proven",
    "historical_bypass_enforcement_not_proven",
    "authenticated_private_ingress_not_implemented",
    "live_app_and_federation_not_proven",
    "durable_replay_burn_not_implemented",
    "grant_import_integration_not_implemented",
)


@dataclass(frozen=True)
class AuthorityKeyPin:
    """Public DER SPKI pin, purpose and identity; no private key or key URL."""

    purpose: str
    key_version: str
    issuer: str
    audience: str
    spki: bytes

    @property
    def spki_digest(self) -> str:
        return "sha256:" + hashlib.sha256(self.spki).hexdigest()


@dataclass(frozen=True)
class AuthorityContext:
    """Exact current snapshot supplied only by an authenticated privileged host.

    This value does not authenticate its loader, root enrollment, clock, native
    observations or durable state. No JSON context loader/default is provided.
    Every verification reparses/rechecks the snapshot and signed record chain.
    ``used_ids`` belongs to the future authority replay domain, not the broker's
    already-recorded observation token-use table. Historical scope confirmation
    is reverified, not treated as a new unspent ceremony.
    """

    keys: tuple[AuthorityKeyPin, ...]
    now: int
    snapshot_created_at: int
    snapshot_expires_at: int
    current_policy_digest: str
    policy_epoch: int
    current_enrollment_digest: str
    enrollment_epoch: int
    registry_request: bytes
    run_link: bytes
    budget_reference: bytes
    acceptance_refs: bytes
    scope_challenge: bytes
    execution_challenge: bytes
    prior_scope_sign_count: int
    current_sign_count: int
    native_reviewer_id: int
    operator_enrollment_digest: str
    enrollment_ceremony_digest: str
    operator_assertion_evidence_digest: str
    assurance_record_digest: str
    observer_receipt_digest: str
    verifier_snapshot_digest: str
    dependency_snapshot_digest: str
    native_evidence_digest: str
    oidc_evidence_digest: str
    joined_observation_digest: str
    token_digest: str
    token_id_digest: str
    joined_observation_expires_at: int
    oidc_issued_at: int
    oidc_expires_at: int
    authority_not_after: int
    clock_uncertainty_seconds: int
    used_ids: frozenset[str]


@dataclass(frozen=True)
class ScopeVerificationBundle:
    """Signed policy/enrollment/input seal plus bound scope and exact bytes."""

    policy_jws: str
    enrollment_jws: str
    input_seal_jws: str
    scope_evidence: bytes
    input_bytes: bytes


@dataclass(frozen=True)
class AuthorityVerificationBundle:
    """Read-only inputs, not an issuer request, grant or privileged handle."""

    scope: ScopeVerificationBundle
    authority_jws: str
    assurance_jws: str
    observer_jws: str


@dataclass(frozen=True)
class AuthorityEvidence:
    """Nonsecret private evidence references; construction is not authentication."""

    kind: str
    record_digest: str
    policy_digest: str
    enrollment_digest: str | None
    input_digest: str | None
    request_id: str | None
    snapshot_digest: str
    verified_at: int
    expires_at: int
    new_sign_count: int | None
    decision: str | None

    @property
    def execution_enabled(self) -> bool:
        return False

    @property
    def requires_reverification(self) -> bool:
        return True

    @property
    def execution_blockers(self) -> tuple[str, ...]:
        return _BLOCKERS

    def to_json(self) -> str:
        return _canonical_bytes({
            **asdict(self), "execution_enabled": False,
            "requires_reverification": True, "execution_blockers": list(_BLOCKERS),
        }).decode("utf-8")

    def to_approval_binding(self) -> object:
        raise AuthorityDenied("authority_execution_unsupported")


def _denied(reason: str, condition: bool) -> None:
    if not condition:
        raise AuthorityDenied(reason)


def _libraries():
    try:
        pins = dict(_PINS)
        if sys.version_info < (3, 13):
            pins["typing_extensions"] = "4.15.0"
        if any(version(name) != expected for name, expected in pins.items()):
            raise ValueError("dependency pin")
        import jwt
        from cryptography.hazmat.primitives import serialization
        from cryptography.hazmat.primitives.asymmetric import ec
        from webauthn import verify_authentication_response
        from webauthn.helpers import decode_credential_public_key, decoded_public_key_to_cryptography
        from webauthn.helpers.structs import CredentialDeviceType
        return jwt, serialization, ec, verify_authentication_response, (
            decode_credential_public_key, decoded_public_key_to_cryptography, CredentialDeviceType,
        )
    except Exception:
        raise AuthorityDenied("authority_dependency_unavailable") from None


def _context(ctx: AuthorityContext) -> dict:
    _denied("authority_invalid_context", type(ctx) is AuthorityContext)
    _denied("authority_invalid_context", type(ctx.keys) is tuple and len(ctx.keys) == 4)
    purposes = {pair[0] for pair in _SIGNED.values()}
    keys = {}
    for key in ctx.keys:
        _denied("authority_invalid_context", type(key) is AuthorityKeyPin)
        validate(key.purpose, SCHEMAS["public_key_pin"]["object"]["purpose"])
        for val in (key.key_version, key.issuer, key.audience):
            validate(val, TEXT)
        _denied("authority_invalid_context", re.fullmatch(r"[A-Za-z0-9._-]{1,128}", key.key_version) is not None)
        _denied("authority_invalid_context", type(key.spki) is bytes and 1 <= len(key.spki) <= 256)
        _denied("authority_invalid_context", key.purpose not in keys)
        keys[key.purpose] = key
    _denied("authority_invalid_context", set(keys) == purposes)
    _denied("authority_pin_mismatch", len({k.spki_digest for k in ctx.keys}) == 4)
    _, serialization, ec, _, _ = _libraries()
    for pin in ctx.keys:
        try:
            public_key = serialization.load_der_public_key(pin.spki)
            if (
                not isinstance(public_key, ec.EllipticCurvePublicKey)
                or not isinstance(public_key.curve, ec.SECP256R1)
                or public_key.public_bytes(
                    serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo,
                ) != pin.spki
            ):
                raise ValueError("invalid pin")
        except Exception:
            raise AuthorityDenied("authority_pin_mismatch") from None
    for item in fields(ctx):
        value = getattr(ctx, item.name)
        if item.name.endswith("_digest"):
            validate(value, DIGEST)
    for val in (
        ctx.now, ctx.snapshot_created_at, ctx.snapshot_expires_at,
        ctx.joined_observation_expires_at, ctx.oidc_issued_at,
        ctx.oidc_expires_at, ctx.authority_not_after,
    ):
        validate(val, TIME)
    for val in (ctx.policy_epoch, ctx.enrollment_epoch, ctx.native_reviewer_id):
        validate(val, ID)
    for val in (ctx.prior_scope_sign_count, ctx.current_sign_count):
        validate(val, {"integer": (0, 2**32 - 1)})
    validate(ctx.clock_uncertainty_seconds, {"integer": (0, 5)})
    _window(ctx.snapshot_created_at, ctx.snapshot_expires_at, ctx.now, ctx.clock_uncertainty_seconds)
    _denied("authority_invalid_context", ctx.snapshot_expires_at - ctx.snapshot_created_at <= 5)
    _denied("authority_invalid_context", type(ctx.used_ids) is frozenset and len(ctx.used_ids) <= 4096)
    for item in ctx.used_ids:
        validate(item, TEXT)
    _denied("authority_replayed", not {p.spki_digest for p in ctx.keys} & ctx.used_ids)
    result = {"keys": keys}
    for field_name, kind in (
        ("registry_request", "registry_request"), ("run_link", "run_link"),
        ("budget_reference", "budget"), ("acceptance_refs", "acceptance_refs"),
        ("scope_challenge", "challenge"), ("execution_challenge", "challenge"),
    ):
        raw = getattr(ctx, field_name)
        _denied("authority_invalid_context", type(raw) is bytes)
        result[field_name] = _data(kind, raw)
    return result


def _snapshot_digest(ctx: AuthorityContext) -> str:
    result = {}
    for item in fields(ctx):
        val = getattr(ctx, item.name)
        if item.name == "keys":
            val = [
                {"purpose": k.purpose, "key_version": k.key_version, "issuer": k.issuer,
                 "audience": k.audience, "spki_digest": k.spki_digest}
                for k in val
            ]
        elif type(val) is bytes:
            val = "sha256:" + hashlib.sha256(val).hexdigest()
        elif type(val) is frozenset:
            val = sorted(val)
        result[item.name] = val
    return _hash(result)


def _window(start: int, end: int, at: int, uncertainty: int = 0) -> None:
    _denied("authority_expired", start <= at - uncertainty and at + uncertainty < end)


def _signed(kind: str, token: str, ctx: AuthorityContext, state: dict) -> dict:
    purpose, typ = _SIGNED[kind]
    pin = state["keys"][purpose]
    _denied("authority_invalid_record", type(token) is str and 1 <= len(token) <= MAX_JSON_BYTES)
    _denied("authority_invalid_record", re.fullmatch(r"[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+", token) is not None)
    header_segment, payload_segment, signature_segment = token.split(".")
    raw_header = _bytes(header_segment, 512)
    header = _json(raw_header, 512)
    _denied("authority_invalid_record", _canonical_bytes(header) == raw_header)
    _denied("authority_pin_mismatch", set(header) == {"alg", "kid", "typ"})
    _denied("authority_pin_mismatch", header == {"alg": "ES256", "kid": pin.key_version, "typ": typ})
    raw_payload = _bytes(payload_segment, 196608)
    _denied("authority_signature_invalid", len(_bytes(signature_segment, 64)) == 64)
    jwt, serialization, ec, _, _ = _libraries()
    try:
        key = serialization.load_der_public_key(pin.spki)
        if not isinstance(key, ec.EllipticCurvePublicKey) or not isinstance(key.curve, ec.SECP256R1):
            raise ValueError("P256 public key required")
        if key.public_bytes(serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo) != pin.spki:
            raise ValueError("SPKI canonicality")
        verified_raw = jwt.PyJWS().decode(token, key=key, algorithms=["ES256"], options={"verify_signature": True})
        if verified_raw != raw_payload:
            raise ValueError("signed bytes changed")
    except Exception:
        raise AuthorityDenied("authority_signature_invalid") from None
    envelope = _json(raw_payload)
    _denied("authority_invalid_record", set(envelope) == {
        "schema_version", "kind", "issuer", "audience", "created_at", "expires_at", "record",
    })
    _denied("authority_invalid_record", type(envelope["schema_version"]) is int and envelope["schema_version"] == 1)
    _denied("authority_binding_mismatch", envelope["kind"] == kind)
    _denied("authority_pin_mismatch", (envelope["issuer"], envelope["audience"]) == (pin.issuer, pin.audience))
    for name in ("created_at", "expires_at"):
        validate(envelope[name], TIME)
    record = _data(kind, _canonical_bytes(envelope["record"]))
    _denied("authority_invalid_record", _canonical_bytes(envelope) == raw_payload)
    _window(envelope["created_at"], envelope["expires_at"], ctx.now, ctx.clock_uncertainty_seconds)
    time_field = {
        "policy": "valid_from", "enrollment": "created_at", "input_seal": "created_at",
        "authority": "confirmation_committed_at", "assurance": "reviewed_at",
        "observer": "verified_at",
    }[kind]
    _denied("authority_binding_mismatch", (
        envelope["created_at"], envelope["expires_at"],
    ) == (record[time_field], record["expires_at"]))
    return record


def _policy(token: str, ctx: AuthorityContext, state: dict) -> dict:
    policy = _signed("policy", token, ctx, state)
    _denied("authority_replayed", _hash(policy) not in ctx.used_ids and policy["policy_id"] not in ctx.used_ids)
    _denied("authority_binding_mismatch", (_hash(policy), policy["epoch"]) == (
        ctx.current_policy_digest, ctx.policy_epoch,
    ))
    _window(policy["valid_from"], policy["expires_at"], ctx.now, ctx.clock_uncertainty_seconds)
    _denied("authority_assurance_missing", policy["acceptance_refs"] == state["acceptance_refs"])
    actual_pins = {p["purpose"]: (p["key_version"], p["spki_digest"]) for p in policy["public_key_pins"]}
    expected_pins = {p.purpose: (p.key_version, p.spki_digest) for p in ctx.keys}
    _denied("authority_pin_mismatch", actual_pins == expected_pins)
    _denied("authority_pin_mismatch", len({p["spki_digest"] for p in policy["public_key_pins"]}) == 4)
    _denied("authority_pin_mismatch", {p["purpose"] for p in policy["transport_pins"]} == {
        "scope_transfer", "observation_transfer", "authority_transfer",
    })
    transport_digests = {p["spki_digest"] for p in policy["transport_pins"]}
    _denied("authority_pin_mismatch", len(transport_digests) == 3 and not transport_digests & {
        p.spki_digest for p in ctx.keys
    })
    issuer = state["keys"]["authority_issuer"]
    _denied("authority_pin_mismatch", (policy["issuer_id"], policy["importer_audience"]) == (
        issuer.issuer, issuer.audience,
    ))
    parsed = urlsplit(policy["origin"])
    _denied("authority_binding_mismatch", re.fullmatch(r"[a-z0-9-]+(?:\.[a-z0-9-]+)+", policy["rp_id"]) is not None)
    _denied("authority_binding_mismatch", policy["origin"] == "https://" + policy["rp_id"])
    _denied("authority_binding_mismatch", parsed.hostname == policy["rp_id"])
    manifest, run, budget = state["registry_request"]["manifest"], state["run_link"], state["budget_reference"]
    _denied("authority_binding_mismatch", (policy["installation_id"], policy["solution_id"]) == (
        manifest["installation_id"], manifest["solution_id"],
    ))
    _denied("authority_binding_mismatch", policy["admission_policy_digest"] == manifest["policy_digest"])
    _denied("authority_binding_mismatch", (policy["native_policy_digest"], policy["oidc_policy_digest"]) == (
        run["native_policy_digest"], run["oidc_policy_digest"],
    ))
    _denied("authority_binding_mismatch", policy["budget"] == budget)
    _denied("authority_binding_mismatch", budget["dispatch_profile_digest"] == manifest["execution_profile_digest"])
    _denied("authority_expired", ctx.now + ctx.clock_uncertainty_seconds < budget["expires_at"])
    _denied("authority_invalid_context", ctx.clock_uncertainty_seconds <= policy["max_clock_uncertainty_seconds"])
    _window(ctx.oidc_issued_at, ctx.oidc_expires_at, ctx.now, ctx.clock_uncertainty_seconds)
    _denied("authority_expired", ctx.now + ctx.clock_uncertainty_seconds < min(
        ctx.joined_observation_expires_at, ctx.authority_not_after,
        ctx.oidc_issued_at + policy["oidc_max_token_age_seconds"],
        run["dispatched_at"] + policy["native_max_run_age_seconds"],
    ))
    return policy


def _enrollment(token: str, ctx: AuthorityContext, state: dict, policy: dict) -> dict:
    enrollment = _signed("enrollment", token, ctx, state)
    _denied("authority_replayed", _hash(enrollment) not in ctx.used_ids and enrollment["enrollment_id"] not in ctx.used_ids)
    _denied("authority_binding_mismatch", (_hash(enrollment), enrollment["epoch"]) == (
        ctx.current_enrollment_digest, ctx.enrollment_epoch,
    ))
    _window(enrollment["created_at"], enrollment["expires_at"], ctx.now, ctx.clock_uncertainty_seconds)
    for name in ("installation_id", "solution_id", "rp_id", "origin"):
        _denied("authority_binding_mismatch", enrollment[name] == policy[name])
    _denied("authority_assurance_missing", enrollment["operator_ceremony_digest"] == ctx.enrollment_ceremony_digest)
    _denied("authority_pin_mismatch", enrollment["root_key_version"] == state["keys"]["enrollment_root"].key_version)
    _denied("authority_assurance_missing", {"scope_author", "execution_approver"} == set(enrollment["roles"]))
    _denied("authority_assurance_missing", _hash(enrollment) != ctx.operator_enrollment_digest)
    _denied("authority_binding_mismatch", enrollment["github_user_id"] == ctx.native_reviewer_id)
    _denied("authority_counter_denied", enrollment["initial_sign_count"] <= ctx.prior_scope_sign_count <= ctx.current_sign_count)
    validate(enrollment["credential_id"], B64)
    _bytes(enrollment["credential_id"], 1024)
    _bytes(enrollment["user_handle"], 64)
    raw_key = _cose(_bytes(enrollment["credential_public_key_cose"], 77))
    _, serialization, _, _, helpers = _libraries()
    credential_key = helpers[1](helpers[0](raw_key))
    credential_der = credential_key.public_bytes(
        serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo,
    )
    credential_digest = "sha256:" + hashlib.sha256(credential_der).hexdigest()
    _denied("authority_pin_mismatch", credential_digest not in {
        p.spki_digest for p in ctx.keys
    } | {p["spki_digest"] for p in policy["transport_pins"]})
    return enrollment


def _cose(raw: bytes) -> bytes:
    # Fixed 77-byte canonical EC2 COSE grammar bounds work BEFORE any CBOR
    # decoder. No extension, nesting, duplicate/indefinite maps, large declared
    # lengths or uncompressed U2F fallback can reach the library.
    _denied("authority_invalid_record", len(raw) == 77)
    _denied("authority_invalid_record", raw[:10] == bytes.fromhex("a5010203262001215820"))
    _denied("authority_invalid_record", raw[42:45] == bytes.fromhex("225820"))
    _, _, _, _, helpers = _libraries()
    try:
        decoded = helpers[0](raw)
        key = helpers[1](decoded)
        _, _, ec, _, _ = _libraries()
        if not isinstance(key, ec.EllipticCurvePublicKey) or not isinstance(key.curve, ec.SECP256R1):
            raise ValueError("ES256 COSE key")
    except Exception:
        raise AuthorityDenied("authority_invalid_record") from None
    return raw


def _assertion(
    assertion: dict, challenge: dict, payload: dict, domain: str,
    enrollment: dict, policy: dict, at: int, prior_count: int,
) -> int:
    _denied("authority_binding_mismatch", challenge["domain"] == domain)
    _denied("authority_binding_mismatch", challenge["payload_digest"] == _hash(payload))
    _denied("authority_binding_mismatch", challenge["enrollment_digest"] == _hash(enrollment))
    _window(challenge["created_at"], challenge["expires_at"], at)
    _denied("authority_expired", challenge["expires_at"] <= min(
        challenge["created_at"] + policy["challenge_lifetime_seconds"], payload["expires_at"],
    ))
    nonce = _bytes(challenge["nonce"], 32)
    expected = hashlib.sha256(
        domain.encode("ascii") + b"\0" + nonce + b"\0" + _canonical_bytes(payload),
    ).digest()
    _denied("authority_binding_mismatch", _bytes(challenge["challenge_bytes"], 32) == expected)
    _denied("authority_binding_mismatch", assertion["credential_id"] == enrollment["credential_id"])
    _denied("authority_binding_mismatch", assertion["user_handle"] == enrollment["user_handle"])
    raw_client = _bytes(assertion["client_data_json"], 3072)
    client = _data("client_data", raw_client)
    _denied("authority_webauthn_denied", client["challenge"] == _b64(expected) and client["origin"] == policy["origin"])
    raw_auth = _bytes(assertion["authenticator_data"], 37)
    _denied("authority_invalid_record", len(raw_auth) == 37 and raw_auth[32] & ~0x05 == 0)
    signature = _bytes(assertion["signature"], 72)
    _, _, _, verify, helpers = _libraries()
    try:
        result = verify(
            credential={
                "id": assertion["credential_id"], "rawId": assertion["credential_id"],
                "type": "public-key",
                "response": {
                    "clientDataJSON": _b64(raw_client), "authenticatorData": _b64(raw_auth),
                    "signature": _b64(signature), "userHandle": assertion["user_handle"],
                },
                "clientExtensionResults": {},
            },
            expected_challenge=expected, expected_rp_id=policy["rp_id"],
            expected_origin=policy["origin"],
            credential_public_key=_cose(_bytes(enrollment["credential_public_key_cose"], 77)),
            credential_current_sign_count=prior_count, require_user_verification=True,
        )
        if (
            result.credential_id != _bytes(enrollment["credential_id"], 1024)
            or type(result.new_sign_count) is not int or result.new_sign_count <= prior_count
            or not result.user_verified or result.credential_backed_up
            or result.credential_device_type != helpers[2].SINGLE_DEVICE
        ):
            raise ValueError("authenticator profile")
        return result.new_sign_count
    except AuthorityDenied:
        raise
    except Exception:
        raise AuthorityDenied("authority_webauthn_denied") from None


def _fresh_scope(ctx: AuthorityContext, state: dict, seal: dict, evidence: dict) -> None:
    # Fresh contract: the caller's locked stored counter k is BOTH the prior
    # and current context count. No post-assertion count is ever accepted.
    _denied("authority_counter_denied", ctx.prior_scope_sign_count == ctx.current_sign_count)
    challenge, run = state["scope_challenge"], state["run_link"]
    request, manifest = state["registry_request"], state["registry_request"]["manifest"]
    _denied("authority_replayed", not {
        challenge["challenge_id"], _hash(challenge), evidence["scope_payload"]["upload_id"],
    } & ctx.used_ids)
    _window(challenge["created_at"], challenge["expires_at"], ctx.now, ctx.clock_uncertainty_seconds)
    _denied("authority_binding_mismatch", (
        run["request_id"], run["registry_digest"], run["manifest_digest"],
        run["scope_evidence_digest"], run["workflow_digest"],
    ) == (
        manifest["request_id"], _hash(request), _hash(manifest),
        _hash(evidence), manifest["control_workflow_digest"],
    ))
    _denied("authority_expired", challenge["created_at"] <= evidence["verified_at"] <= seal["created_at"] <= run["dispatched_at"] <= run["registered_at"] <= ctx.now - ctx.clock_uncertainty_seconds)
    _denied("authority_expired", ctx.now + ctx.clock_uncertainty_seconds < run["expires_at"])


def _scope(bundle: ScopeVerificationBundle, ctx: AuthorityContext, state: dict, *, fresh: bool = False) -> tuple:
    _denied("authority_invalid_record", type(bundle) is ScopeVerificationBundle)
    _denied("authority_invalid_context", type(fresh) is bool)
    policy = _policy(bundle.policy_jws, ctx, state)
    enrollment = _enrollment(bundle.enrollment_jws, ctx, state, policy)
    seal = _signed("input_seal", bundle.input_seal_jws, ctx, state)
    _denied("authority_invalid_record", type(bundle.scope_evidence) is bytes)
    evidence = _data("scope_evidence", bundle.scope_evidence)
    payload = evidence["scope_payload"]
    _denied("authority_replayed", not {
        seal["seal_id"], _hash(seal), payload["scope_id"], evidence["evidence_id"], _hash(evidence),
    } & ctx.used_ids)
    request, manifest = state["registry_request"], state["registry_request"]["manifest"]
    _denied("authority_binding_mismatch", payload["registry_request"] == request)
    _denied("authority_binding_mismatch", payload["registry_digest"] == seal["registry_digest"] == _hash(request))
    _denied("authority_binding_mismatch", seal["scope_payload_digest"] == _hash(payload))
    _denied("authority_binding_mismatch", seal["scope_evidence_digest"] == _hash(evidence))
    _denied("authority_binding_mismatch", seal["request_id"] == manifest["request_id"])
    _denied("authority_binding_mismatch", seal["issuer_id"] == policy["issuer_id"] and seal["audience"] == policy["importer_audience"])
    for name in ("installation_id", "solution_id"):
        _denied("authority_binding_mismatch", seal[name] == policy[name])
    _denied("authority_binding_mismatch", payload["authority_policy_digest"] == seal["authority_policy_digest"] == _hash(policy))
    _denied("authority_binding_mismatch", payload["separation_policy_digest"] == policy["separation_policy_digest"])
    _denied("authority_binding_mismatch", payload["enrollment_digest"] == evidence["enrollment_digest"] == seal["enrollment_digest"] == _hash(enrollment))
    _denied("authority_binding_mismatch", payload["enrollment_epoch"] == enrollment["epoch"])
    _denied("authority_binding_mismatch", payload["github_user_id"] == enrollment["github_user_id"])
    _denied("authority_assurance_missing", payload["acceptance_refs"] == policy["acceptance_refs"])
    _denied("authority_binding_mismatch", payload["budget"] == policy["budget"])
    raw = bundle.input_bytes
    _denied("authority_invalid_record", type(raw) is bytes and 1 <= len(raw) <= policy["max_input_bytes"])
    _denied("authority_invalid_record", not raw.startswith(b"\xef\xbb\xbf"))
    raw.decode("utf-8", errors="strict")
    digest = "sha256:" + hashlib.sha256(raw).hexdigest()
    _denied("authority_binding_mismatch", payload["input_digest"] == seal["input_digest"] == manifest["input_digest"] == digest)
    _denied("authority_binding_mismatch", payload["input_byte_count"] == seal["input_byte_count"] == len(raw))
    _denied("authority_binding_mismatch", evidence["challenge_record_digest"] == _hash(state["scope_challenge"]))
    _window(payload["created_at"], payload["expires_at"], ctx.now, ctx.clock_uncertainty_seconds)
    _denied("authority_expired", manifest["created_at"] <= payload["created_at"] <= evidence["verified_at"] <= seal["created_at"] <= ctx.now - ctx.clock_uncertainty_seconds)
    _denied("authority_expired", ctx.now + ctx.clock_uncertainty_seconds < seal["expires_at"] <= evidence["expires_at"] <= payload["expires_at"] <= min(
        manifest["expires_at"], policy["expires_at"], enrollment["expires_at"], policy["budget"]["expires_at"],
    ))
    if fresh:
        _fresh_scope(ctx, state, seal, evidence)
    count = _assertion(
        evidence["assertion"], state["scope_challenge"], payload, "FDO/scope/v1",
        enrollment, policy, evidence["verified_at"], ctx.prior_scope_sign_count,
    )
    if fresh:
        _denied("authority_counter_denied", count > ctx.current_sign_count)
    else:
        _denied("authority_counter_denied", count <= ctx.current_sign_count)
    return policy, enrollment, seal, evidence, count


def _authority(bundle: AuthorityVerificationBundle, ctx: AuthorityContext, state: dict) -> tuple:
    _denied("authority_invalid_record", type(bundle) is AuthorityVerificationBundle)
    policy, enrollment, seal, scope, _ = _scope(bundle.scope, ctx, state)
    assurance = _signed("assurance", bundle.assurance_jws, ctx, state)
    observer = _signed("observer", bundle.observer_jws, ctx, state)
    authority = _signed("authority", bundle.authority_jws, ctx, state)
    consent, run = authority["consent"], state["run_link"]
    request, manifest = state["registry_request"], state["registry_request"]["manifest"]
    _denied("authority_assurance_missing", authority["assurance_record_digest"] == _hash(assurance) == ctx.assurance_record_digest)
    _denied("authority_binding_mismatch", authority["observer_receipt_digest"] == _hash(observer) == ctx.observer_receipt_digest)
    _denied("authority_binding_mismatch", consent["run_link"] == run and consent["run_link_digest"] == _hash(run))
    _denied("authority_binding_mismatch", consent["registry_digest"] == run["registry_digest"] == observer["registry_digest"] == _hash(request))
    _denied("authority_binding_mismatch", consent["manifest_digest"] == run["manifest_digest"] == _hash(manifest))
    _denied("authority_binding_mismatch", consent["request_id"] == run["request_id"] == observer["request_id"] == manifest["request_id"])
    _denied("authority_binding_mismatch", consent["scope_evidence_digest"] == authority["scope_evidence_digest"] == run["scope_evidence_digest"] == _hash(scope))
    _denied("authority_binding_mismatch", consent["input_seal_digest"] == _hash(seal))
    _denied("authority_binding_mismatch", consent["enrollment_digest"] == authority["enrollment_digest"] == _hash(enrollment))
    _denied("authority_binding_mismatch", consent["enrollment_epoch"] == enrollment["epoch"])
    _denied("authority_binding_mismatch", consent["github_reviewer_id"] == observer["native_reviewer_id"] == enrollment["github_user_id"] == ctx.native_reviewer_id)
    _denied("authority_binding_mismatch", consent["authority_policy_digest"] == assurance["authority_policy_digest"] == _hash(policy))
    _denied("authority_binding_mismatch", consent["admission_policy_digest"] == policy["admission_policy_digest"])
    _denied("authority_binding_mismatch", consent["separation_policy_digest"] == policy["separation_policy_digest"])
    _denied("authority_assurance_missing", consent["acceptance_refs"] == assurance["acceptance_refs"] == policy["acceptance_refs"])
    _denied("authority_binding_mismatch", consent["budget"] == policy["budget"])
    _denied("authority_binding_mismatch", (consent["issuer_id"], consent["audience"]) == (policy["issuer_id"], policy["importer_audience"]))
    _denied("authority_binding_mismatch", observer["observer_id"] == state["keys"]["observer_verification"].issuer and observer["audience"] == state["keys"]["observer_verification"].audience)
    _denied("authority_binding_mismatch", observer["run_link_digest"] == _hash(run))
    for name in ("native_policy_digest", "oidc_policy_digest"):
        _denied("authority_binding_mismatch", observer[name] == run[name] == policy[name])
    _denied("authority_binding_mismatch", run["workflow_digest"] == manifest["control_workflow_digest"])
    for name in (
        "native_evidence_digest", "oidc_evidence_digest", "joined_observation_digest",
        "token_digest", "token_id_digest", "verifier_snapshot_digest", "dependency_snapshot_digest",
    ):
        _denied("authority_binding_mismatch", observer[name] == getattr(ctx, name))
    _denied("authority_binding_mismatch", consent["joined_observation_digest"] == observer["joined_observation_digest"])
    _denied("authority_binding_mismatch", consent["broker_registration_digest"] == observer["broker_registration_digest"])
    _denied("authority_expired", observer["expires_at"] <= min(
        ctx.joined_observation_expires_at, ctx.oidc_expires_at,
        ctx.oidc_issued_at + policy["oidc_max_token_age_seconds"],
        run["dispatched_at"] + policy["native_max_run_age_seconds"],
    ))
    _denied("authority_assurance_missing", assurance["operator_enrollment_digest"] == ctx.operator_enrollment_digest)
    _denied("authority_assurance_missing", assurance["operator_assertion_evidence_digest"] == ctx.operator_assertion_evidence_digest)
    _denied("authority_assurance_missing", (assurance["repository_id"], assurance["environment_id"], assurance["workflow_digest"]) == (
        run["repository_id"], run["environment_id"], run["workflow_digest"],
    ))
    _window(assurance["reviewed_at"], assurance["expires_at"], ctx.now, ctx.clock_uncertainty_seconds)
    _denied("authority_expired", assurance["expires_at"] - assurance["reviewed_at"] <= policy["bypass_review_window_seconds"])
    _denied("authority_binding_mismatch", authority["consent_digest"] == _hash(consent))
    _denied("authority_binding_mismatch", authority["challenge_record_digest"] == _hash(state["execution_challenge"]))
    confirmed = authority["confirmation_committed_at"]
    _denied("authority_expired", manifest["created_at"] <= run["dispatched_at"] <= run["registered_at"] <= observer["verified_at"] <= consent["created_at"] <= confirmed <= ctx.now - ctx.clock_uncertainty_seconds)
    ceiling = min(
        manifest["expires_at"], policy["expires_at"], enrollment["expires_at"],
        seal["expires_at"], scope["expires_at"], run["expires_at"], observer["expires_at"],
        assurance["expires_at"], policy["budget"]["expires_at"],
        state["execution_challenge"]["expires_at"], consent["expires_at"],
        confirmed + policy["import_lifetime_seconds"],
        state["execution_challenge"]["expires_at"],
        ctx.joined_observation_expires_at, ctx.oidc_expires_at, ctx.authority_not_after,
        ctx.oidc_issued_at + policy["oidc_max_token_age_seconds"],
        run["dispatched_at"] + policy["native_max_run_age_seconds"],
    )
    _denied("authority_expired", confirmed < authority["expires_at"] <= ceiling and ctx.now + ctx.clock_uncertainty_seconds < authority["expires_at"])
    replay_ids = (
        authority["authority_id"], consent["decision_id"], manifest["request_id"],
        state["execution_challenge"]["challenge_id"], ctx.token_digest, ctx.token_id_digest,
        _hash([run["repository_id"], run["run_id"], 1, run["gate_environment"]]),
    )
    _denied("authority_replayed", not set(replay_ids) & ctx.used_ids)
    count = _assertion(
        authority["assertion"], state["execution_challenge"], consent, "FDO/consent/v1",
        enrollment, policy, confirmed, ctx.current_sign_count,
    )
    return policy, enrollment, authority, count


def _evidence(kind: str, data: dict, policy: dict, enrollment: dict | None, ctx: AuthorityContext, count: int | None = None) -> AuthorityEvidence:
    return AuthorityEvidence(
        kind, _hash(data), _hash(policy), _hash(enrollment) if enrollment else None,
        _state_manifest(ctx)["input_digest"] if enrollment else None,
        _state_manifest(ctx)["request_id"] if enrollment else None, _snapshot_digest(ctx),
        ctx.now, min(
            data["expires_at"], policy["expires_at"], ctx.snapshot_expires_at,
            ctx.authority_not_after, enrollment["expires_at"] if enrollment else policy["expires_at"],
        ) - ctx.clock_uncertainty_seconds,
        count, data["consent"]["decision"] if kind == "authority" else None,
    )


def _state_manifest(ctx: AuthorityContext) -> dict:
    return _data("registry_request", ctx.registry_request)["manifest"]


def _run(operation, *args) -> AuthorityEvidence:
    try:
        return operation(*args)
    except AuthorityDenied:
        raise
    except Exception:
        raise AuthorityDenied("authority_invalid_record") from None


def verify_policy(policy_jws: str, context: AuthorityContext) -> AuthorityEvidence:
    """Reverify a root-pinned policy against exact current context.

    Parameters
    ----------
    policy_jws : str
        Original fixed-profile signed policy envelope.
    context : AuthorityContext
        Externally authenticated current roots and snapshot.

    Returns
    -------
    AuthorityEvidence
        Execution-disabled policy evidence only.

    Raises
    ------
    AuthorityDenied
        Closed signature, schema, pin, freshness or binding denial.
    """
    def operation():
        state = _context(context)
        policy = _policy(policy_jws, context, state)
        return _evidence("policy", policy, policy, None, context)
    return _run(operation)


def verify_enrollment(policy_jws: str, enrollment_jws: str, context: AuthorityContext) -> AuthorityEvidence:
    """Reverify signed enrollment/role/custody statement without inferring a ceremony.

    Parameters
    ----------
    policy_jws : str
        Original root-signed policy envelope.
    enrollment_jws : str
        Original enrollment-root-signed statement.
    context : AuthorityContext
        Externally authenticated current epochs, roots and counters.

    Returns
    -------
    AuthorityEvidence
        Read-only statement/key/role binding evidence, not custody proof.

    Raises
    ------
    AuthorityDenied
        Closed signature, schema, pin, role, freshness or binding denial.
    """
    def operation():
        state = _context(context)
        policy = _policy(policy_jws, context, state)
        enrollment = _enrollment(enrollment_jws, context, state, policy)
        return _evidence("enrollment", enrollment, policy, enrollment, context)
    return _run(operation)


def verify_scope(bundle: ScopeVerificationBundle, context: AuthorityContext) -> AuthorityEvidence:
    """Reverify exact signed scope/input chain and historical assertion, read-only.

    Parameters
    ----------
    bundle : ScopeVerificationBundle
        Signed policy, enrollment, seal, scope evidence and exact bytes.
    context : AuthorityContext
        Authenticated current state plus the original issued scope challenge.

    Returns
    -------
    AuthorityEvidence
        Read-only bound input/scope evidence; no admission or new ceremony.

    Raises
    ------
    AuthorityDenied
        Closed signature, scope, input, role or WebAuthn denial.
    """
    def operation():
        state = _context(context)
        policy, enrollment, seal, _, count = _scope(bundle, context, state)
        return _evidence("scope", seal, policy, enrollment, context, count)
    return _run(operation)


def verify_fresh_scope(bundle: ScopeVerificationBundle, context: AuthorityContext) -> AuthorityEvidence:
    """Verify a NEW signed scope assertion against a locked pre-assertion counter.

    Parameters
    ----------
    bundle : ScopeVerificationBundle
        Completed signed policy, enrollment, input seal, scope evidence and
        exact input bytes. A pending unsigned scope is not accepted.
    context : AuthorityContext
        Externally authenticated current snapshot whose ``prior_scope_sign_count``
        and ``current_sign_count`` both equal the caller's locked stored counter
        ``k``, plus the exact stored live scope challenge and current run link.

    Returns
    -------
    AuthorityEvidence
        Execution-disabled ``fresh_scope`` evidence with the verified counter
        ``n > k``. Nothing is persisted, burned or granted.

    Raises
    ------
    AuthorityDenied
        Closed counter, signature, binding, freshness, replay or WebAuthn denial.

    Notes
    -----
    Historical ``verify_scope`` semantics are unchanged. The caller must hold
    its store lock, persist ``n`` and burn identifiers itself; context, pin,
    clock and stored counter authenticity remain external prerequisites.
    """
    def operation():
        state = _context(context)
        policy, enrollment, seal, _, count = _scope(bundle, context, state, fresh=True)
        result = _evidence("fresh_scope", seal, policy, enrollment, context, count)
        run = state["run_link"]
        return replace(result, expires_at=min(
            result.expires_at,
            min(
                state["scope_challenge"]["expires_at"], run["expires_at"],
                run["dispatched_at"] + policy["native_max_run_age_seconds"],
            ) - context.clock_uncertainty_seconds,
        ))
    return _run(operation)


def verify_authority(bundle: AuthorityVerificationBundle, context: AuthorityContext) -> AuthorityEvidence:
    """Independently reverify the complete chain and current consent assertion.

    Parameters
    ----------
    bundle : AuthorityVerificationBundle
        Original signed envelopes, scope evidence and exact private input bytes.
    context : AuthorityContext
        Explicit externally authenticated fresh snapshot, roots and unused-state
        references. A constructed class or JSON cannot prove its provenance.

    Returns
    -------
    AuthorityEvidence
        Execution-disabled nonsecret private evidence, not a grant/linear handle.
        The future importer must independently verify again with fresh context.

    Raises
    ------
    AuthorityDenied
        Closed parse, pin, crypto, binding, freshness or replay-snapshot denial.

    Notes
    -----
    Calls actual pinned WebAuthn/PyJWT verification; reads dependency metadata
    only, not caller paths or installation files. Makes no network/model/grant-
    store call, persists no counter and does not burn the snapshot.
    """
    def operation():
        state = _context(context)
        policy, enrollment, authority, count = _authority(bundle, context, state)
        return _evidence("authority", authority, policy, enrollment, context, count)
    return _run(operation)
