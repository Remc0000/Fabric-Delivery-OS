"""Fixed version-1 record grammar; never an input-supplied schema or policy."""

import re


def _object(fields: dict, optional: tuple[str, ...] = ()) -> dict:
    return {"object": fields, "optional": optional}


def _array(item: dict, minimum: int, maximum: int) -> dict:
    return {"array": item, "min": minimum, "max": maximum}


def _const(value: object) -> dict:
    return {"const": value}


def _ref(name: str) -> dict:
    return {"ref": name}


def _nullable(value: dict) -> dict:
    return {"nullable": value}


TEXT = {"text": 256}
DIGEST = {"text": 71, "pattern": r"sha256:[0-9a-f]{64}"}
UUID = {"text": 36, "pattern": r"[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}"}
TIME = {"integer": (0, 2**63 - 1)}
ID = {"integer": (1, 2**63 - 1)}
COUNT = {"integer": (0, 2**32 - 1)}
B64 = {"text": 4096, "pattern": r"[A-Za-z0-9_-]+"}
HASH_B64 = {"text": 43, "pattern": r"[A-Za-z0-9_-]{43}"}
ORIGIN = {"text": 512, "pattern": r"https://[^/]+"}
VERSION = _const(1)

SCHEMAS = {
    "acceptance_refs": _object({
        "consent_semantics": DIGEST, "bypass_assurance": DIGEST,
        "enrollment_assurance": DIGEST, "software_scope": DIGEST,
    }),
    "assurance_versions": _object({
        "consent": _const("native_and_independent_private_confirmation_v1"),
        "bypass": _const("operator_configuration_review_not_platform_attestation_v1"),
        "enrollment": _const("operator_witnessed_dedicated_key_v1"),
    }),
    "public_key_pin": _object({
        "purpose": {"enum": ("policy_root", "enrollment_root", "observer_verification", "authority_issuer")},
        "key_version": TEXT, "spki_digest": DIGEST,
    }),
    "transport_pin": _object({
        "service_id": TEXT,
        "purpose": {"enum": ("scope_transfer", "observation_transfer", "authority_transfer")},
        "audience": TEXT, "spki_digest": DIGEST,
    }),
    "policy": _object({
        "schema_version": VERSION, "policy_id": UUID, "epoch": ID,
        "installation_id": TEXT, "solution_id": TEXT, "issuer_id": TEXT,
        "importer_audience": TEXT, "rp_id": TEXT, "origin": ORIGIN,
        "accepted_route": _const("native_and_independent_private_confirmation"),
        "acceptance_refs": _ref("acceptance_refs"),
        "assurance_versions": _ref("assurance_versions"),
        "admission_policy_digest": DIGEST, "separation_policy_digest": DIGEST,
        "native_policy_digest": DIGEST, "oidc_policy_digest": DIGEST,
        "native_max_run_age_seconds": {"integer": (1, 3600)},
        "oidc_max_token_age_seconds": {"integer": (1, 600)},
        "budget": _ref("budget"),
        "public_key_pins": _array(_ref("public_key_pin"), 4, 4),
        "transport_pins": _array(_ref("transport_pin"), 3, 3),
        "challenge_lifetime_seconds": {"integer": (1, 120)},
        "import_lifetime_seconds": {"integer": (1, 60)},
        "max_input_bytes": {"integer": (1, 65536)},
        "max_clock_uncertainty_seconds": {"integer": (0, 5)},
        "bypass_review_window_seconds": {"integer": (1, 86400)},
        "valid_from": TIME, "expires_at": TIME,
    }),
    "enrollment": _object({
        "schema_version": VERSION, "enrollment_id": UUID, "epoch": ID,
        "installation_id": TEXT, "solution_id": TEXT, "github_user_id": ID,
        "credential_id": B64, "credential_public_key_cose": B64,
        "user_handle": B64, "rp_id": TEXT, "origin": ORIGIN,
        "roles": _array({"enum": ("scope_author", "execution_approver", "enrollment_operator", "cancellation_operator")}, 1, 4),
        "credential_assurance": _const("operator_witnessed_dedicated_key"),
        "attestation_evidence_digest": _const(None),
        "operator_ceremony_digest": DIGEST, "root_key_version": TEXT,
        "created_at": TIME, "expires_at": TIME, "initial_sign_count": COUNT,
    }),
    "manifest": _object({
        "schema_version": VERSION, "request_id": UUID, "installation_id": TEXT,
        "solution_id": TEXT, "action": _const("analyze"), "input_digest": DIGEST,
        "artifact_digest": _const(None), "target_baseline_digest": DIGEST,
        "environment": _const(None), "policy_digest": DIGEST,
        "execution_profile_digest": DIGEST, "framework_digest": DIGEST,
        "control_workflow_digest": DIGEST, "tool_snapshot_digest": DIGEST,
        "skill_snapshot_digest": DIGEST,
        "permitted_effects": _array({"enum": ("model:invoke", "private:result")}, 2, 2),
        "created_at": TIME, "expires_at": TIME,
    }),
    "issue": _object({
        "repository_id": ID, "issue_number": ID, "repository_private": _const(True),
        "revision_digest": DIGEST,
    }),
    "registry_request": _object({"manifest": _ref("manifest"), "issue": _ref("issue")}),
    "budget": _object({
        "authorization_digest": DIGEST, "price_card_digest": DIGEST,
        "dispatch_profile_digest": DIGEST,
        "currency": {"text": 3, "pattern": r"[A-Z]{3}"},
        "max_reservation_units": ID, "expires_at": TIME,
    }),
    "scope_payload": _object({
        "schema_version": VERSION, "scope_id": UUID, "upload_id": UUID,
        "registry_request": _ref("registry_request"), "registry_digest": DIGEST,
        "input_digest": DIGEST, "input_byte_count": {"integer": (1, 65536)},
        "enrollment_digest": DIGEST, "enrollment_epoch": ID, "github_user_id": ID,
        "authority_policy_digest": DIGEST, "separation_policy_digest": DIGEST,
        "budget": _ref("budget"), "acceptance_refs": _ref("acceptance_refs"),
        "created_at": TIME, "expires_at": TIME, "decision": _const("accept_scope"),
    }),
    "input_seal": _object({
        "schema_version": VERSION, "seal_id": UUID, "issuer_id": TEXT,
        "audience": TEXT, "request_id": UUID, "installation_id": TEXT,
        "solution_id": TEXT, "scope_payload_digest": DIGEST,
        "scope_evidence_digest": DIGEST, "registry_digest": DIGEST,
        "input_digest": DIGEST, "input_byte_count": {"integer": (1, 65536)},
        "media_type": _const("text/plain; charset=utf-8"), "storage_object_id": UUID,
        "enrollment_digest": DIGEST, "authority_policy_digest": DIGEST,
        "created_at": TIME, "expires_at": TIME,
    }),
    "assertion": _object({
        "credential_id": B64, "client_data_json": B64, "authenticator_data": B64,
        "signature": B64, "user_handle": _nullable(B64),
        "client_extension_results": _object({}),
    }),
    "challenge": _object({
        "schema_version": VERSION, "challenge_id": UUID,
        "domain": {"enum": ("FDO/scope/v1", "FDO/consent/v1")},
        "nonce": HASH_B64, "challenge_bytes": HASH_B64, "payload_digest": DIGEST,
        "session_digest": DIGEST, "enrollment_digest": DIGEST,
        "created_at": TIME, "expires_at": TIME, "state": _const("created"),
    }),
    "scope_evidence": _object({
        "schema_version": VERSION, "evidence_id": UUID,
        "scope_payload": _ref("scope_payload"), "challenge_record_digest": DIGEST,
        "assertion": _ref("assertion"), "enrollment_digest": DIGEST,
        "verified_at": TIME, "expires_at": TIME,
    }),
    "run_link": _object({
        "schema_version": VERSION, "dispatch_id": UUID, "request_id": UUID,
        "manifest_digest": DIGEST, "registry_digest": DIGEST,
        "scope_evidence_digest": DIGEST, "repository_id": ID,
        "repository_owner_id": {"text": 19, "pattern": r"[1-9][0-9]{0,18}"},
        "workflow_id": ID,
        "workflow_path": {"text": 256, "pattern": r"\.github/workflows/[A-Za-z0-9_.-]+\.ya?ml"},
        "workflow_commit": {"text": 40, "pattern": r"[0-9a-f]{40}"},
        "workflow_digest": DIGEST,
        "trusted_ref": {"text": 256, "pattern": r"refs/heads/[A-Za-z0-9._/-]+"},
        "run_id": ID, "run_attempt": VERSION, "gate_environment": TEXT,
        "environment_id": ID, "native_policy_digest": DIGEST, "oidc_policy_digest": DIGEST,
        "dispatch_api_version": _const("2026-03-10"), "dispatch_body_digest": DIGEST,
        "dispatch_response_digest": DIGEST, "dispatched_at": TIME,
        "registered_at": TIME, "expires_at": TIME,
    }),
    "consent": _object({
        "schema_version": VERSION, "decision_id": UUID,
        "decision": {"enum": ("approve", "reject")}, "request_id": UUID,
        "registry_digest": DIGEST, "manifest_digest": DIGEST,
        "input_seal_digest": DIGEST, "scope_evidence_digest": DIGEST,
        "enrollment_digest": DIGEST, "enrollment_epoch": ID, "github_reviewer_id": ID,
        "authority_policy_digest": DIGEST, "admission_policy_digest": DIGEST,
        "separation_policy_digest": DIGEST, "run_link": _ref("run_link"),
        "run_link_digest": DIGEST, "broker_registration_digest": DIGEST,
        "joined_observation_digest": DIGEST, "budget": _ref("budget"),
        "acceptance_refs": _ref("acceptance_refs"), "issuer_id": TEXT,
        "audience": TEXT, "created_at": TIME, "expires_at": TIME,
    }),
    "authority": _object({
        "schema_version": VERSION, "authority_id": UUID, "consent": _ref("consent"),
        "consent_digest": DIGEST, "assertion": _ref("assertion"),
        "challenge_record_digest": DIGEST, "scope_evidence_digest": DIGEST,
        "enrollment_digest": DIGEST, "assurance_record_digest": DIGEST,
        "observer_receipt_digest": DIGEST, "confirmation_committed_at": TIME,
        "expires_at": TIME,
    }),
    "assurance": _object({
        "schema_version": VERSION, "assurance_id": UUID, "authority_policy_digest": DIGEST,
        "acceptance_refs": _ref("acceptance_refs"), "repository_id": ID,
        "environment_id": ID, "workflow_digest": DIGEST,
        "reviewed_setting": _const("disallow_admin_bypass"),
        "evidence_provenance": _const("authenticated_operator_configuration_review_not_platform_attestation"),
        "operator_enrollment_digest": DIGEST, "operator_assertion_evidence_digest": DIGEST,
        "reviewed_at": TIME, "expires_at": TIME,
    }),
    "observer": _object({
        "schema_version": VERSION, "receipt_id": UUID, "observer_id": TEXT,
        "audience": TEXT, "request_id": UUID, "registry_digest": DIGEST,
        "broker_registration_digest": DIGEST, "joined_observation_digest": DIGEST,
        "run_link_digest": DIGEST, "native_reviewer_id": ID,
        "native_policy_digest": DIGEST, "oidc_policy_digest": DIGEST,
        "native_evidence_digest": DIGEST, "oidc_evidence_digest": DIGEST,
        "token_digest": DIGEST, "token_id_digest": DIGEST,
        "verifier_snapshot_digest": DIGEST, "dependency_snapshot_digest": DIGEST,
        "app_provenance_evidence_digest": DIGEST, "verified_at": TIME, "expires_at": TIME,
    }),
    # Chromium randomly adds this exact signed GREASE member to clientDataJSON
    # (components/webauthn/core/browser/client_data_json.cc). Only this exact
    # key/value is tolerated; every other unknown member still fails closed.
    "client_data": _object({
        "type": _const("webauthn.get"), "challenge": HASH_B64, "origin": ORIGIN,
        "crossOrigin": _const(False),
        "other_keys_can_be_added_here": _const(
            "do not compare clientDataJSON against a template. See https://goo.gl/yabPex",
        ),
    }, optional=("crossOrigin", "other_keys_can_be_added_here")),
}


def validate(value: object, schema: dict, depth: int = 0, nodes: list | None = None) -> None:
    """Validate only this closed grammar, with bounded work and strict scalars."""
    nodes = [0] if nodes is None else nodes
    nodes[0] += 1
    if depth > 24 or nodes[0] > 4096:
        raise ValueError("record complexity")
    if "ref" in schema:
        validate(value, SCHEMAS[schema["ref"]], depth + 1, nodes)
    elif "nullable" in schema:
        if value is not None:
            validate(value, schema["nullable"], depth + 1, nodes)
    elif "const" in schema:
        if type(value) is not type(schema["const"]) or value != schema["const"]:
            raise ValueError("constant")
    elif "enum" in schema:
        if type(value) is not str or value not in schema["enum"]:
            raise ValueError("enum")
    elif "integer" in schema:
        if type(value) is not int or not schema["integer"][0] <= value <= schema["integer"][1]:
            raise ValueError("integer")
    elif "text" in schema:
        if (
            type(value) is not str or not value or value != value.strip()
            or len(value.encode("utf-8")) > schema["text"]
            or any(ord(c) < 32 or ord(c) == 127 for c in value)
            or ("pattern" in schema and re.fullmatch(schema["pattern"], value) is None)
        ):
            raise ValueError("text")
    elif "array" in schema:
        if type(value) is not list or not schema["min"] <= len(value) <= schema["max"]:
            raise ValueError("array")
        if any(value[i] == value[j] for i in range(len(value)) for j in range(i)):
            raise ValueError("duplicate")
        for item in value:
            validate(item, schema["array"], depth + 1, nodes)
    elif "object" in schema:
        if type(value) is not dict:
            raise ValueError("object")
        fields = schema["object"]
        if not set(fields) - set(schema["optional"]) <= set(value) <= set(fields):
            raise ValueError("fields")
        for name, item in value.items():
            validate(item, fields[name], depth + 1, nodes)
    else:
        raise ValueError("unsupported grammar")
