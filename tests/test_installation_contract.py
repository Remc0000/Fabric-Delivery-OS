from dataclasses import asdict, FrozenInstanceError, replace
import json
import unittest

from fabric_delivery_core.installation_contract import (
    HUMAN_ROLES, DeclaredHuman, HumanRoleAssignment, InstallationContract,
    InstallationContractDenied, InstallationRolePolicy, RoleSeparation,
    validate_installation_contract,
)


PRIVATE = "SYNTHETIC_PRIVATE_INSTALLATION"
PAIR = RoleSeparation("implementation_reviewer", "production_deployment_approver")


def contract(profile="solo", pairs=(), different=()):
    return InstallationContract(
        PRIVATE, InstallationRolePolicy(PRIVATE, "v1", profile, pairs, 1),
        tuple(
            HumanRoleAssignment(role, DeclaredHuman("human", 202 if role in different else 101))
            for role in HUMAN_ROLES
        ), 1,
    )


class InstallationContractTests(unittest.TestCase):
    def assert_denied(self, reason, operation, *args, **kwargs):
        with self.assertRaises(InstallationContractDenied) as error:
            operation(*args, **kwargs)
        self.assertEqual(error.exception.reason, reason)
        self.assertEqual(str(error.exception), reason)
        self.assertNotIn(PRIVATE, repr(error.exception))
        self.assertIsNone(error.exception.__cause__)

    def test_solo_shared_human_roundtrip_is_inert_and_deeply_frozen(self):
        original = contract()
        decoded = InstallationContract.from_json(
            json.dumps(dict(reversed(list(asdict(original).items()))))
        )
        self.assertEqual(decoded, original)
        self.assertEqual(decoded.digest, original.digest)
        report = validate_installation_contract(decoded)
        output = json.loads(report.to_json())
        self.assertEqual(output["status"], "declared_valid")
        self.assertEqual(output["scope"], "offline_only")
        self.assertEqual(output["authentication"], "unknown")
        self.assertIs(output["execution_enabled"], False)
        self.assertEqual(output["live_execution"], "unsupported")
        self.assertNotIn(PRIVATE, report.to_json())
        self.assertNotIn("github_user_id", report.to_json())
        self.assertEqual(report.contract_digest, original.digest)
        for record in (original, original.policy, original.assignments[0], report):
            self.assertNotIn(PRIVATE, repr(record))
            self.assertFalse(hasattr(record, "__dict__"))
        with self.assertRaises(FrozenInstanceError):
            decoded.assignments[0].human.github_user_id = 303
        with self.assertRaises(FrozenInstanceError):
            decoded.policy.profile = "separated"
        with self.assertRaises(TypeError):
            decoded.assignments[0] = decoded.assignments[1]
        self.assertNotEqual(replace(original.policy, version="v2").digest, original.policy.digest)

    def test_separated_checks_only_explicit_pairs_and_denies_each_conflict(self):
        self.assert_denied(
            "installation_separation_conflict", validate_installation_contract,
            contract("separated", (PAIR,)),
        )
        accepted = contract("separated", (PAIR,), ("production_deployment_approver",))
        self.assertEqual(validate_installation_contract(accepted).authentication, "unknown")
        second = RoleSeparation("specification_build_approver", "acceptant")
        expanded = replace(
            accepted, policy=replace(accepted.policy, required_separations=(PAIR, second)),
        )
        self.assert_denied(
            "installation_separation_conflict", validate_installation_contract, expanded,
        )
        self.assertEqual(
            validate_installation_contract(
                contract("separated", (PAIR, second), ("production_deployment_approver", "acceptant")),
            ).execution_enabled, False,
        )

    def test_complete_known_roles_and_bound_policy_are_required(self):
        original = contract()
        self.assert_denied(
            "installation_incomplete_assignments", replace, original,
            assignments=original.assignments[:-1],
        )
        self.assert_denied(
            "installation_duplicate_role", replace, original,
            assignments=original.assignments[:-1] + (original.assignments[0],),
        )
        self.assert_denied(
            "installation_unknown_role", HumanRoleAssignment,
            "agent_reviewer", DeclaredHuman("human", 101),
        )
        self.assert_denied(
            "installation_policy_mismatch", replace, original,
            policy=replace(original.policy, installation_id="different"),
        )
        self.assert_denied("installation_invalid_record", validate_installation_contract, asdict(original))

    def test_nonhuman_and_non_numeric_or_boolean_identities_are_denied(self):
        for kind in ("agent", "service_account", "github_app", "bot", "Human", None):
            with self.subTest(kind=kind):
                self.assert_denied("installation_nonhuman_principal", DeclaredHuman, kind, 101)
        for identity in (True, False, 0, -1, "101", 1.0, 2**63, None):
            with self.subTest(identity=identity):
                self.assert_denied("installation_invalid_record", DeclaredHuman, "human", identity)
        for kind, identity in (("github_app", 101), ("human", True)):
            data = asdict(contract())
            data["assignments"][0]["human"] = {"kind": kind, "github_user_id": identity}
            self.assert_denied(
                "installation_nonhuman_principal" if kind != "human" else "installation_invalid_record",
                InstallationContract.from_json, json.dumps(data),
            )

    def test_explicit_pair_policy_has_no_defaults_or_contradictions(self):
        original = contract().policy
        for profile, pairs in (
            ("solo", (PAIR,)), ("separated", ()),
            ("separated", (PAIR, PAIR)),
            ("separated", (PAIR, RoleSeparation(PAIR.second_role, PAIR.first_role))),
        ):
            with self.subTest(profile=profile, pairs=pairs):
                self.assert_denied(
                    "installation_invalid_separation", replace, original,
                    profile=profile, required_separations=pairs,
                )
        self.assert_denied(
            "installation_invalid_separation", RoleSeparation, HUMAN_ROLES[0], HUMAN_ROLES[0],
        )
        self.assert_denied(
            "installation_unknown_role", RoleSeparation, HUMAN_ROLES[0], "unknown",
        )
        self.assert_denied("installation_invalid_record", replace, original, required_separations=[])
        self.assert_denied("installation_invalid_record", replace, original, profile="automatic")

    def test_strict_json_denies_unknown_missing_duplicate_and_wrong_shapes(self):
        original = asdict(contract())
        modifications = []
        for key in ("schema_version", "policy", "assignments"):
            missing = original.copy()
            del missing[key]
            modifications.append(missing)
        modifications.append(dict(original, execution_enabled=True))
        nested = asdict(contract())
        nested["policy"]["approval"] = True
        modifications.append(nested)
        nested = asdict(contract())
        del nested["policy"]["required_separations"]
        modifications.append(nested)
        nested = asdict(contract())
        nested["assignments"][0]["human"]["verified"] = True
        modifications.append(nested)
        modifications.extend((dict(original, assignments={}), dict(original, policy=[]), []))
        for data in modifications:
            with self.subTest(data=data):
                self.assert_denied(
                    "installation_invalid_json", InstallationContract.from_json, json.dumps(data),
                )
        for text in (
            '{"schema_version":1,"schema_version":1}',
            contract().to_json().replace('"kind":"human"', '"kind":"human","kind":"human"', 1),
            '{"schema_version":NaN}', '{"schema_version":Infinity}', "{", "\ud800", b"{}",
        ):
            with self.subTest(text=repr(text)):
                self.assert_denied("installation_invalid_json", InstallationContract.from_json, text)
        for version in (True, 0, 2, "1"):
            self.assert_denied(
                "installation_unsupported_schema", InstallationContract.from_json,
                json.dumps(dict(original, schema_version=version)),
            )
            self.assert_denied(
                "installation_unsupported_schema", replace, contract().policy, schema_version=version,
            )
        self.assert_denied(
            "installation_size_limit", InstallationContract.from_json, " " * 65537,
        )

    def test_all_nested_records_roundtrip_and_validation_rechecks_forged_state(self):
        original = contract("separated", (PAIR,), ("production_deployment_approver",))
        for record in (
            original, original.policy, PAIR, original.assignments[0],
            original.assignments[0].human,
        ):
            self.assertEqual(type(record).from_json(record.to_json()), record)
        # Frozen Python records are not a security boundary against a privileged caller.
        object.__setattr__(original.assignments[0].human, "kind", "agent")
        self.assert_denied(
            "installation_nonhuman_principal", validate_installation_contract, original,
        )


if __name__ == "__main__":
    unittest.main()
