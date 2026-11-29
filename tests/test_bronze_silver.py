"""Independent synthetic release tests; no installation or source observations."""

import ast
import base64
import copy
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import shutil
import socket
import unittest
from unittest.mock import patch
from uuid import uuid4

from fabric_delivery_core.bronze_silver import compile_bronze_silver


def synthetic_contract():
    """Ten invented tables, including ordinary authentication-like column names."""
    tables = []
    for index in range(10):
        tables.append({
            "source_table": f"Synthetic{index}", "target_table": f"synthetic_{index}",
            "source_version": 0, "expected_rows": 2, "max_rows": 10,
            "columns": [
                {"name": "TenantID", "spark_type": "int", "nullable": False},
                {"name": "ID", "spark_type": "int", "nullable": False},
                {"name": "Amount", "spark_type": "decimal(38,18)", "nullable": True},
                {"name": "PasswordHash", "spark_type": "binary", "nullable": True},
                {"name": "AccessToken", "spark_type": "string", "nullable": True},
                {"name": "ParentTenantID", "spark_type": "int", "nullable": True},
                {"name": "ParentID", "spark_type": "int", "nullable": True},
            ],
            "primary_key": ["TenantID", "ID"],
        })
    return {
        "schema_version": 1, "environment": "dev",
        "workspace_id": "11111111-1111-4111-8111-111111111111",
        "lakehouse_id": "22222222-2222-4222-8222-222222222222",
        "source_schema": "dbo", "target_schema": "silver",
        "notebook_name": "Synthetic Silver", "max_runtime_seconds": 60,
        "tables": tables,
        "foreign_keys": [{
            "table": "Synthetic1", "columns": ["ParentTenantID", "ParentID"],
            "referenced_table": "Synthetic0", "referenced_columns": ["TenantID", "ID"],
        }],
    }


def exact_digest(value):
    return "sha256:" + hashlib.sha256(value).hexdigest()


class BronzeSilverCompilerTests(unittest.TestCase):
    def setUp(self):
        self.directory = Path(__file__).resolve().parents[1] / ".test-state" / str(uuid4())
        self.directory.mkdir(parents=True)
        self.addCleanup(shutil.rmtree, self.directory)
        self.contract = synthetic_contract()

    def compile(self, value=None, *, text=None, output=None):
        source = self.directory / (str(uuid4()) + ".json")
        source.write_text(
            text if text is not None else json.dumps(self.contract if value is None else value),
            encoding="utf-8", newline="",
        )
        destination = output or self.directory / str(uuid4())
        result = compile_bronze_silver(source, destination)
        return destination, result

    def rejected(self, value=None, *, text=None):
        destination = self.directory / str(uuid4())
        with self.assertRaises((ValueError, TypeError)):
            self.compile(value, text=text, output=destination)
        self.assertFalse(destination.exists(), "invalid input must not create a release")

    def test_ten_tables_preserve_every_column_and_decimal_in_frozen_configuration(self):
        destination, _ = self.compile()
        self.assertEqual(json.loads((destination / "contract.json").read_text()), self.contract)
        notebook = json.loads((destination / "development.notebook.ipynb").read_text())
        namespace = {}
        exec("".join(notebook["cells"][1]["source"]), namespace)
        self.assertEqual(namespace["CONFIG"], self.contract)
        self.assertEqual(len(namespace["CONFIG"]["tables"]), 10)

    def test_manifest_hashes_every_exact_artifact_and_records_no_live_proof(self):
        destination, report = self.compile()
        release = json.loads((destination / "release.json").read_text())
        paths = [item["path"] for item in release["files"]]
        expected = {
            "contract.json", "silver.worker.py", "development.notebook.ipynb",
            "development.create.json", "development.validation.notebook.ipynb",
            "development.validation.create.json", "silver.bootstrap.plan.json",
            "silver.bootstrap.sql",
        }
        self.assertEqual(set(paths), expected)
        self.assertEqual(len(paths), len(expected))
        self.assertEqual({p.name for p in destination.iterdir()}, expected | {"release.json"})
        for item in release["files"]:
            self.assertEqual(item["digest"], exact_digest((destination / item["path"]).read_bytes()))
        canonical = json.dumps(self.contract, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        self.assertEqual(release["contract_digest"], exact_digest(canonical.encode()))
        self.assertIs(release["execution_enabled"], False)
        self.assertIs(release["promotion_supported"], False)
        self.assertEqual(release["original_sql_fidelity"], "unproven")
        summary = report.to_json()
        self.assertNotIn("Synthetic", summary)
        self.assertNotIn(str(destination), summary)
        self.assertNotIn(self.contract["workspace_id"], summary)

    def test_notebook_binding_code_cells_and_payloads_are_exact_and_inert(self):
        destination, _ = self.compile()
        for prefix in ("development", "development.validation"):
            with self.subTest(prefix=prefix):
                raw = (destination / (prefix + ".notebook.ipynb")).read_bytes()
                notebook = json.loads(raw)
                self.assertEqual(notebook["nbformat"], 4)
                binding = notebook["metadata"]["dependencies"]["lakehouse"]
                self.assertEqual(binding["default_lakehouse"], self.contract["lakehouse_id"])
                self.assertEqual(
                    binding["default_lakehouse_workspace_id"], self.contract["workspace_id"]
                )
                ids = []
                for cell in notebook["cells"]:
                    self.assertEqual(cell["cell_type"], "code")
                    self.assertIsNone(cell["execution_count"])
                    self.assertEqual(cell["outputs"], [])
                    ids.append(cell["id"])
                    ast.parse("".join(cell["source"]))
                self.assertEqual(len(ids), len(set(ids)))
                payload = json.loads((destination / (prefix + ".create.json")).read_text())
                self.assertEqual(payload["definition"]["format"], "ipynb")
                part, = payload["definition"]["parts"]
                self.assertEqual(part["payloadType"], "InlineBase64")
                self.assertEqual(base64.b64decode(part["payload"], validate=True), raw)

    def test_compilation_never_uses_network_process_or_worker(self):
        with patch.object(socket.socket, "connect", side_effect=AssertionError("network")), \
             patch("socket.create_connection", side_effect=AssertionError("network")), \
             patch("subprocess.Popen", side_effect=AssertionError("process")), \
             patch("fabric_delivery_core.silver_runtime.run_silver",
                   side_effect=AssertionError("worker")):
            self.compile()

    def test_artifacts_are_deterministic_but_source_bytes_are_hashed_without_reformatting(self):
        text = json.dumps(self.contract, indent=2) + "\n"
        first, _ = self.compile(text=text)
        second, _ = self.compile(text=text)
        for path in first.iterdir():
            self.assertEqual(path.read_bytes(), (second / path.name).read_bytes())
        self.assertEqual((first / "contract.json").read_bytes(), text.encode())

    def test_existing_empty_or_partial_directory_is_not_adopted_or_overwritten(self):
        for state in ("empty", "partial", "complete"):
            destination = self.directory / state
            if state == "complete":
                self.compile(output=destination)
            else:
                destination.mkdir()
                if state == "partial":
                    (destination / "silver.worker.py").write_bytes(b"synthetic incomplete")
            before = {p.name: p.read_bytes() for p in destination.iterdir()}
            with self.subTest(state=state), self.assertRaises(ValueError):
                self.compile(output=destination)
            self.assertEqual(before, {p.name: p.read_bytes() for p in destination.iterdir()})

    def test_interrupted_artifact_or_manifest_publication_is_never_complete_or_reusable(self):
        original = Path.open
        for stage in ("artifact", "publication"):
            destination = self.directory / stage

            def fail_artifact(path, *args, **kwargs):
                if path.name == "development.notebook.ipynb":
                    raise OSError("synthetic interruption")
                return original(path, *args, **kwargs)

            fault = (
                patch.object(Path, "open", fail_artifact) if stage == "artifact"
                else patch("fabric_delivery_core.bronze_silver.os.link",
                           side_effect=OSError("synthetic interruption"))
            )
            with self.subTest(stage=stage):
                with fault, self.assertRaises(ValueError):
                    self.compile(output=destination)
                self.assertTrue(destination.is_dir())
                self.assertFalse((destination / "release.json").exists())
                before = {p.name: p.read_bytes() for p in destination.iterdir()}
                with self.assertRaises(ValueError):
                    self.compile(output=destination)
                self.assertEqual(before, {p.name: p.read_bytes() for p in destination.iterdir()})

    def test_malformed_duplicate_unknown_and_nonfinite_json_fail_before_release(self):
        raw = json.dumps(self.contract)
        for text in (
            "", "{", "[]", "null", raw + "{}",
            raw[:-1] + ',"environment":"dev"}',
            raw.replace('"source_version": 0', '"source_version": 0, "source_version": 1', 1),
            raw.replace('"name": "ID"', '"name": "ID", "name": "ID"', 1),
            raw.replace('"source_version": 0', '"source_version": NaN', 1),
            raw.replace('"source_version": 0', '"source_version": Infinity', 1),
            raw.replace('"source_version": 0', '"source_version": -Infinity', 1),
            raw.replace('"source_version": 0', '"source_version": 1e999', 1),
        ):
            with self.subTest(text=text[:40]):
                self.rejected(text=text)
        for location in ("root", "table", "column", "fk"):
            value = copy.deepcopy(self.contract)
            target = {
                "root": value, "table": value["tables"][0],
                "column": value["tables"][0]["columns"][0], "fk": value["foreign_keys"][0],
            }[location]
            target["unknown"] = "synthetic"
            with self.subTest(location=location):
                self.rejected(value)

    def test_every_required_field_is_required_without_defaults(self):
        for location in ("root", "table", "column", "fk"):
            original = {
                "root": self.contract, "table": self.contract["tables"][0],
                "column": self.contract["tables"][0]["columns"][0],
                "fk": self.contract["foreign_keys"][0],
            }[location]
            for key in original:
                value = copy.deepcopy(self.contract)
                target = {
                    "root": value, "table": value["tables"][0],
                    "column": value["tables"][0]["columns"][0], "fk": value["foreign_keys"][0],
                }[location]
                del target[key]
                with self.subTest(location=location, key=key):
                    self.rejected(value)

    def test_dev_guid_and_schema_guards_cannot_be_expanded(self):
        changes = [
            ("environment", item) for item in ("development", "test", "prod", "DEV", None)
        ] + [
            (key, item) for key in ("workspace_id", "lakehouse_id")
            for item in ("", "not-guid", "00000000-0000-0000-0000-000000000000",
                         "{11111111-1111-4111-8111-111111111111}", 1)
        ] + [
            (key, "AAAAAAAA-AAAA-4AAA-8AAA-AAAAAAAAAAAA")
            for key in ("workspace_id", "lakehouse_id")
        ] + [
            ("source_schema", item) for item in ("gold", "silver", "DBO", "Bronze", None)
        ] + [
            ("target_schema", item) for item in ("dbo", "gold", "Silver", None)
        ] + [
            ("schema_version", item) for item in (True, 1.0, "1", 0, 2, None)
        ]
        for key, item in changes:
            value = copy.deepcopy(self.contract)
            value[key] = item
            with self.subTest(key=key, item=item):
                self.rejected(value)

    def test_explicit_bronze_and_dbo_source_schemas_are_preserved_in_artifacts(self):
        for schema in ("bronze", "dbo"):
            value = copy.deepcopy(self.contract)
            value["source_schema"] = schema
            with self.subTest(schema=schema):
                destination, _ = self.compile(value)
                self.assertEqual(json.loads((destination / "contract.json").read_text()), value)
                for prefix in ("development", "development.validation"):
                    notebook = json.loads(
                        (destination / (prefix + ".notebook.ipynb")).read_text()
                    )
                    namespace = {}
                    exec("".join(notebook["cells"][1]["source"]), namespace)
                    self.assertEqual(namespace["CONFIG"], value)
                    self.assertEqual(namespace["CONFIG"]["target_schema"], "silver")

    def test_numeric_and_nullable_fields_reject_coercion_and_out_of_bounds(self):
        for key, invalid in (
            ("source_version", (-1, 2_147_483_648, True, 0.0, "0", None)),
            ("expected_rows", (-1, 11, True, 2.0, "2", None)),
            ("max_rows", (0, 10_000_001, True, 10.0, "10", None)),
            ("max_runtime_seconds", (0, 1801, True, 60.0, "60", None)),
            ("nullable", (0, 1, "true", None)),
        ):
            for item in invalid:
                value = copy.deepcopy(self.contract)
                target = (
                    value if key == "max_runtime_seconds" else
                    value["tables"][0]["columns"][0] if key == "nullable" else value["tables"][0]
                )
                target[key] = item
                with self.subTest(key=key, item=item):
                    self.rejected(value)

    def test_valid_boundary_values_and_zero_rows_do_not_invent_keys_or_counts(self):
        value = copy.deepcopy(self.contract)
        value["max_runtime_seconds"] = 1800
        value["tables"][0].update(source_version=2_147_483_647, expected_rows=0, max_rows=10_000_000)
        destination, _ = self.compile(value)
        self.assertEqual(json.loads((destination / "contract.json").read_text()), value)

    def test_duplicate_table_column_and_projection_names_are_denied(self):
        for kind in ("source", "target", "column", "column_case", "source_case", "target_case"):
            value = copy.deepcopy(self.contract)
            if kind.startswith("column"):
                name = "TenantID" if kind == "column" else "tenantid"
                value["tables"][0]["columns"][1]["name"] = name
            else:
                field = "source_table" if kind.startswith("source") else "target_table"
                name = value["tables"][0][field]
                value["tables"][1][field] = name.upper() if kind.endswith("case") else name
            with self.subTest(kind=kind):
                self.rejected(value)

    def test_invalid_keys_and_composite_relationships_fail_without_inference(self):
        for key in ([], ["Absent"], ["TenantID", "TenantID"], ["tenantid"], "ID", None):
            value = copy.deepcopy(self.contract)
            value["tables"][0]["primary_key"] = key
            with self.subTest(primary_key=key):
                self.rejected(value)
        for change in (
            {"table": "synthetic_1"}, {"referenced_table": "synthetic_0"},
            {"columns": []}, {"columns": ["ParentID"]},
            {"columns": ["ParentID", "ParentID"]}, {"columns": ["Absent", "ParentID"]},
            {"referenced_columns": ["ID", "TenantID"]},
            {"referenced_columns": ["TenantID"]},
            {"referenced_table": "Absent"}, {"table": "synthetic1"},
        ):
            value = copy.deepcopy(self.contract)
            value["foreign_keys"][0].update(change)
            with self.subTest(change=change):
                self.rejected(value)
        value = copy.deepcopy(self.contract)
        value["foreign_keys"] *= 2
        self.rejected(value)
        value = copy.deepcopy(self.contract)
        value["tables"][1]["columns"][-1]["spark_type"] = "bigint"
        self.rejected(value)

    def test_decimal_and_unsupported_types_cannot_be_silently_cast(self):
        for datatype in ("decimal(39,0)", "decimal(18,19)", "decimal(0,0)", "decimal(18,-1)",
                         "decimal(18, 2)", "DECIMAL(18,2)", "array<int>", "varchar(20)", None):
            value = copy.deepcopy(self.contract)
            value["tables"][0]["columns"][2]["spark_type"] = datatype
            with self.subTest(datatype=datatype):
                self.rejected(value)

    def test_table_column_relationship_arrays_are_bounded_and_typed(self):
        for item in ([], None, {}, self.contract["tables"] + [copy.deepcopy(self.contract["tables"][0])]):
            value = copy.deepcopy(self.contract)
            value["tables"] = item
            with self.subTest(tables_type=type(item), length=len(item) if item is not None else None):
                self.rejected(value)
        for field, item in (
            ("columns", []), ("columns", None), ("columns", {}),
            ("columns", [
                {"name": f"Column{i}", "spark_type": "int", "nullable": True}
                for i in range(1025)
            ]),
        ):
            value = copy.deepcopy(self.contract)
            value["tables"][0][field] = item
            self.rejected(value)
        for item in (None, {}, self.contract["foreign_keys"] * 101):
            value = copy.deepcopy(self.contract)
            value["foreign_keys"] = item
            self.rejected(value)

    def test_unsafe_identifiers_and_implicit_lineage_configuration_are_denied(self):
        for item in ("", "../outside", "x.y", "x`y", "x\ncontrol", "x;DROP", "x" * 129):
            for field in ("source_table", "target_table"):
                value = copy.deepcopy(self.contract)
                value["tables"][0][field] = item
                with self.subTest(field=field, item=item):
                    self.rejected(value)
            value = copy.deepcopy(self.contract)
            value["tables"][0]["columns"][2]["name"] = item
            self.rejected(value)
        for option in ("lineage", "lineage_columns", "overwrite", "filter", "target_workspace_id"):
            value = copy.deepcopy(self.contract)
            value[option] = True
            self.rejected(value)

    def test_competing_compilations_publish_only_one_complete_release(self):
        source = self.directory / "race-contract.json"
        source.write_text(json.dumps(self.contract), encoding="utf-8")
        destination = self.directory / "race"

        def attempt():
            try:
                compile_bronze_silver(source, destination)
                return "ready"
            except ValueError:
                return "refused"

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(lambda _: attempt(), range(2)))
        self.assertCountEqual(results, ["ready", "refused"])
        release = json.loads((destination / "release.json").read_text())
        for item in release["files"]:
            self.assertEqual(item["digest"], exact_digest((destination / item["path"]).read_bytes()))

    def test_compiler_refuses_non_d_or_relative_paths_before_opening_them(self):
        for item in ("relative.json", r"C:\synthetic.json", r"\\server\share\synthetic.json",
                     r"D:\synthetic.json:alternate", r"D:\safe\..\synthetic.json"):
            with self.subTest(path=item), \
                 patch.object(Path, "open", side_effect=AssertionError("must not open")), \
                 self.assertRaises(ValueError):
                compile_bronze_silver(item, self.directory / "unused")
        source = self.directory / "safe.json"
        source.write_text(json.dumps(self.contract), encoding="utf-8")
        for item in ("relative-output", r"C:\unused", r"\\server\share\unused", r"D:\x:alternate"):
            with self.subTest(output=item), \
                 patch.object(Path, "open", side_effect=AssertionError("must not open")), \
                 self.assertRaises(ValueError):
                compile_bronze_silver(source, item)


if __name__ == "__main__":
    unittest.main()
