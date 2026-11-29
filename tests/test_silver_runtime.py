"""Semantic fake Spark tests of real generated workers, never live execution.

The fake evaluates the worker's actual predicates, joins, duplicate groups and
multiset comparisons. It does not mock any worker quality-validation function.
"""

from collections import Counter
import copy
from decimal import Decimal
import json
import math
from pathlib import Path
import re
import shutil
import socket
from types import ModuleType, SimpleNamespace
import unittest
from unittest.mock import patch
from uuid import uuid4

from fabric_delivery_core.bronze_silver import compile_bronze_silver


def runtime_contract(table_count=2):
    tables = [{
        "source_table": f"Source{i}", "target_table": f"target_{i}",
        "source_version": 3, "expected_rows": 2, "max_rows": 10,
        "columns": [
            {"name": "TenantID", "spark_type": "int", "nullable": False},
            {"name": "ID", "spark_type": "int", "nullable": False},
            {"name": "ParentTenantID", "spark_type": "int", "nullable": True},
            {"name": "ParentID", "spark_type": "int", "nullable": True},
            {"name": "Amount", "spark_type": "decimal(38,18)", "nullable": True},
            {"name": "PasswordHash", "spark_type": "binary", "nullable": True},
            {"name": "AccessToken", "spark_type": "string", "nullable": True},
        ],
        "primary_key": ["TenantID", "ID"],
    } for i in range(table_count)]
    return {
        "schema_version": 1, "environment": "dev",
        "workspace_id": "11111111-1111-4111-8111-111111111111",
        "lakehouse_id": "22222222-2222-4222-8222-222222222222",
        "source_schema": "dbo", "target_schema": "silver",
        "notebook_name": "Synthetic Worker", "max_runtime_seconds": 60,
        "tables": tables,
        "foreign_keys": [] if table_count == 1 else [{
            "table": "Source1", "columns": ["ParentTenantID", "ParentID"],
            "referenced_table": "Source0", "referenced_columns": ["TenantID", "ID"],
        }],
    }


def quoted(schema, table):
    return f"`{schema}`.`{table}`"


class Expression:
    def __init__(self, evaluate, name=None):
        self.evaluate = evaluate
        self.name = name

    def alias(self, name):
        return Expression(self.evaluate, name)

    def isNull(self):
        return Expression(lambda row: self.evaluate(row) is None)

    def rlike(self, pattern):
        return Expression(lambda row: (
            self.evaluate(row) is not None and re.search(pattern, self.evaluate(row)) is not None
        ))

    def __eq__(self, other):
        return Expression(lambda row: self.evaluate(row) == other)

    def __gt__(self, other):
        return Expression(lambda row: self.evaluate(row) is not None and self.evaluate(row) > other)

    def __or__(self, other):
        return Expression(lambda row: bool(self.evaluate(row)) or bool(other.evaluate(row)))

    def __invert__(self):
        return Expression(lambda row: not self.evaluate(row))


class Functions:
    @staticmethod
    def col(name):
        name = name.strip("`")
        return Expression(lambda row: row[name], name)

    @staticmethod
    def trim(expression):
        return Expression(lambda row: (
            None if expression.evaluate(row) is None else expression.evaluate(row).strip()
        ))

    @staticmethod
    def length(expression):
        return Expression(lambda row: (
            None if expression.evaluate(row) is None else len(expression.evaluate(row))
        ))

    @staticmethod
    def isnan(expression):
        return Expression(lambda row: (
            expression.evaluate(row) is not None and math.isnan(expression.evaluate(row))
        ))

    @staticmethod
    def abs(expression):
        return Expression(lambda row: (
            None if expression.evaluate(row) is None else abs(expression.evaluate(row))
        ))


def field(column):
    return SimpleNamespace(
        name=column["name"], nullable=column["nullable"],
        dataType=SimpleNamespace(simpleString=lambda: column["spark_type"]),
    )


class Frame:
    def __init__(self, spark, name, rows, columns):
        self.spark, self.name = spark, name
        self.rows = copy.deepcopy(rows)
        self.columns = copy.deepcopy(columns)
        self.schema = SimpleNamespace(fields=[field(column) for column in self.columns])

    def derived(self, rows, columns=None):
        return Frame(self.spark, self.name, rows, self.columns if columns is None else columns)

    def count(self):
        self.spark.events.append(("count", self.name, len(self.rows)))
        return len(self.rows)

    def limit(self, bound):
        self.spark.events.append(("limit", self.name, bound))
        return self.derived(self.rows[:bound])

    def select(self, *items):
        expressions = [Functions.col(item) if isinstance(item, str) else item for item in items]
        mapping = {column["name"]: column for column in self.columns}
        columns = []
        for expr in expressions:
            source = mapping.get(expr.name)
            columns.append(copy.deepcopy(source) if source else {
                "name": expr.name, "spark_type": "int", "nullable": True,
            })
        rows = [{expr.name: expr.evaluate(row) for expr in expressions} for row in self.rows]
        return self.derived(rows, columns)

    def filter(self, expression):
        return self.derived([row for row in self.rows if expression.evaluate(row)])

    def groupBy(self, *keys):
        def count():
            grouped = Counter(tuple(row[key] for key in keys) for row in self.rows)
            rows = [dict(zip(keys, values), count=total) for values, total in grouped.items()]
            columns = self.columns + [{"name": "count", "spark_type": "bigint", "nullable": False}]
            return self.derived(rows, columns)
        return SimpleNamespace(count=count)

    def join(self, other, keys, how):
        if how != "left_anti":
            raise AssertionError("unexpected join")
        parents = {tuple(row[key] for key in keys) for row in other.rows}
        return self.derived([row for row in self.rows if tuple(row[key] for key in keys) not in parents])

    def exceptAll(self, other):
        names = [column["name"] for column in self.columns]
        remaining = Counter(tuple(row[name] for name in names) for row in other.rows)
        difference = []
        for row in self.rows:
            key = tuple(row[name] for name in names)
            if remaining[key]:
                remaining[key] -= 1
            else:
                difference.append(row)
        return self.derived(difference)

    def persist(self, storage):
        self.spark.events.append(("persist", self.name, storage))
        self.spark.cached.append(self)
        return self

    def unpersist(self):
        self.spark.events.append(("unpersist", self.name))

    def collect(self):
        raise AssertionError("source or target rows must never be collected")

    @property
    def write(self):
        return Writer(self)


class Writer:
    def __init__(self, frame):
        self.frame = frame
        self.kind = self.mode_name = None

    def format(self, kind):
        self.kind = kind
        return self

    def mode(self, mode):
        self.mode_name = mode
        return self

    def saveAsTable(self, name):
        spark = self.frame.spark
        spark.events.append(("write", name, self.kind, self.mode_name))
        if self.kind != "delta" or self.mode_name != "errorifexists":
            raise AssertionError("unsafe writer mode")
        if name in spark.frames:
            raise AssertionError("must not overwrite")
        if spark.write_failure == name:
            raise OSError("SYNTHETIC_PRIVATE_ERROR_MUST_NOT_LEAK")
        output = Frame(spark, name, self.frame.rows, self.frame.columns)
        if spark.corrupt_target:
            spark.corrupt_target(output)
        spark.frames[name] = output
        spark.metadata[name] = {"format": "delta", "sizeInBytes": 20, "numFiles": 1}
        spark.versions[name] = 0


class Metadata:
    def __init__(self, rows):
        self.rows = rows

    def select(self, *names):
        return Metadata([{name: row[name] for name in names} for row in self.rows])

    def limit(self, count):
        return Metadata(self.rows[:count])

    def collect(self):
        return copy.deepcopy(self.rows)


class Reader:
    def __init__(self, spark):
        self.spark, self.version = spark, None

    def format(self, kind):
        if kind != "delta":
            raise AssertionError("source must be delta")
        return self

    def option(self, name, value):
        if name != "versionAsOf":
            raise AssertionError("unpinned or unexpected option")
        self.version = value
        return self

    def table(self, name):
        if self.version != str(self.spark.versions[name]):
            raise AssertionError("read not pinned")
        self.spark.events.append(("read", name, self.version))
        return self.spark.frames[name]


class Spark:
    def __init__(self, contract):
        self.events, self.cached = [], []
        self.frames, self.metadata, self.versions = {}, {}, {}
        self.schema_exists = True
        self.listed_targets = []
        self.write_failure = self.corrupt_target = None
        self.history_hook = self.exists_hook = self.list_hook = None
        self.read = Reader(self)
        self.catalog = SimpleNamespace(
            databaseExists=self.database_exists, listTables=self.list_tables,
            tableExists=self.table_exists,
        )
        for table in contract["tables"]:
            name = quoted(contract["source_schema"], table["source_table"])
            rows = [{
                "TenantID": 1, "ID": index + 1,
                "ParentTenantID": 1 if index == 0 else None,
                "ParentID": 1 if index == 0 else 999,
                "Amount": Decimal("12345678901234567890.123456789012345678"),
                "PasswordHash": b"SYNTHETIC_NOT_A_REAL_HASH",
                "AccessToken": "SYNTHETIC_NOT_A_TOKEN",
            } for index in range(2)]
            self.frames[name] = Frame(self, name, rows, table["columns"])
            self.metadata[name] = {"format": "delta", "sizeInBytes": 20, "numFiles": 1}
            self.versions[name] = table["source_version"]

    def database_exists(self, schema):
        if schema != "silver":
            raise AssertionError("unexpected schema")
        return self.schema_exists

    def list_tables(self, schema):
        if schema != "silver":
            raise AssertionError("unexpected schema")
        return self.list_hook() if self.list_hook else self.listed_targets

    def table_exists(self, name):
        return self.exists_hook(name) if self.exists_hook else name in self.frames

    def sql(self, statement):
        self.events.append(("sql", statement))
        if statement.startswith("DESCRIBE DETAIL "):
            name = statement.removeprefix("DESCRIBE DETAIL ")
            return Metadata([self.metadata[name]])
        if statement.startswith("DESCRIBE HISTORY ") and statement.endswith(" LIMIT 1"):
            name = statement.removeprefix("DESCRIBE HISTORY ").removesuffix(" LIMIT 1")
            version = self.history_hook(name) if self.history_hook else self.versions[name]
            return Metadata([{"version": version}])
        raise AssertionError("DDL or unapproved SQL")


class SilverRuntimeTests(unittest.TestCase):
    def setUp(self):
        self.directory = Path(__file__).resolve().parents[1] / ".test-state" / str(uuid4())
        self.directory.mkdir(parents=True)
        self.addCleanup(shutil.rmtree, self.directory)
        self.contract = runtime_contract()
        self.spark = Spark(self.contract)
        self.batch = str(uuid4())
        self.context = {
            "currentWorkspaceId": self.contract["workspace_id"],
            "defaultLakehouseWorkspaceId": self.contract["workspace_id"],
            "defaultLakehouseId": self.contract["lakehouse_id"],
        }
        self.output = []
        self.exits = []
        self.namespace = None

    def modules(self):
        modules = {name: ModuleType(name) for name in ("pyspark", "pyspark.sql", "notebookutils")}
        modules["pyspark"].StorageLevel = SimpleNamespace(DISK_ONLY="DISK_ONLY")
        modules["pyspark.sql"].functions = Functions
        modules["notebookutils"].runtime = SimpleNamespace(context=self.context)
        modules["notebookutils"].notebook = SimpleNamespace(
            exit=lambda value: self.exits.append(json.loads(value)),
        )
        return modules

    def execute(self, validation=False):
        source = self.directory / (str(uuid4()) + ".json")
        source.write_text(json.dumps(self.contract), encoding="utf-8", newline="")
        destination = self.directory / str(uuid4())
        compile_bronze_silver(source, destination)
        prefix = "development.validation" if validation else "development"
        notebook = json.loads((destination / (prefix + ".notebook.ipynb")).read_text())
        namespace = {"spark": self.spark}
        self.namespace = namespace
        with patch.dict("sys.modules", self.modules()), \
             patch.object(socket.socket, "connect", side_effect=AssertionError("network forbidden")), \
             patch("socket.create_connection", side_effect=AssertionError("network forbidden")), \
             patch("subprocess.Popen", side_effect=AssertionError("process forbidden")), \
             patch("builtins.print", side_effect=lambda value, **_: self.output.append(json.loads(value))):
            for index, cell in enumerate(notebook["cells"]):
                exec("".join(cell["source"]), namespace)
                if index == 0:
                    namespace["fdos_batch_id"] = self.batch
        return namespace

    def source(self, index):
        return self.spark.frames[quoted(self.contract["source_schema"], f"Source{index}")]

    def assert_no_writes(self):
        self.assertFalse([event for event in self.spark.events if event[0] == "write"])
        self.assertFalse([name for name in self.spark.frames if name.startswith("`silver`")])

    def assert_closed_failure(self, reason, validation=False):
        prior_exits = len(self.exits)
        with self.assertRaisesRegex(ValueError, "^" + reason + "$"):
            self.execute(validation=validation)
        self.assertEqual(len(self.exits), prior_exits, "fixed failure must never emit success exit")

    def test_generated_ten_table_worker_preserves_values_columns_and_preflights_all_before_write(self):
        self.contract = runtime_contract(10)
        self.spark = Spark(self.contract)
        self.execute()
        writes = [event for event in self.spark.events if event[0] == "write"]
        self.assertEqual(len(writes), 10)
        first = next(i for i, event in enumerate(self.spark.events) if event[0] == "write")
        prior = self.spark.events[:first]
        for index, table in enumerate(self.contract["tables"]):
            source = quoted("dbo", table["source_table"])
            self.assertIn(("read", source, "3"), prior)
            self.assertIn(("count", source, 2), prior)
            target = self.spark.frames[quoted("silver", table["target_table"])]
            self.assertEqual(target.columns, table["columns"])
            self.assertEqual(target.rows, self.spark.frames[source].rows)
        self.assertTrue(all(event[2:] == ("delta", "errorifexists") for event in writes))
        self.assertTrue(all(event[1].startswith("DESCRIBE ") for event in self.spark.events
                            if event[0] == "sql"))
        self.assertEqual(self.output[-1], {
            "event": "silver_postwrite_verified", "table_count": 10,
            "original_sql_fidelity": "unproven",
        })
        self.assertEqual(self.exits, [{
            "schema_version": 1, "status": "worker_returned", "stage": "load",
            "batch_id": self.batch, "table_count": 10,
            "independent_validation_required": True,
            "original_sql_fidelity": "unproven", "native_grant_claim": False,
        }])

    def test_nullable_composite_fk_match_simple_preserves_exempt_rows(self):
        self.source(1).rows[1]["ParentTenantID"] = None
        self.source(1).rows[1]["ParentID"] = 999
        self.execute()
        target = self.spark.frames[quoted("silver", "target_1")]
        self.assertEqual(target.rows, self.source(1).rows)
        self.assertEqual(len(target.rows), 2)

    def test_configured_source_schema_quotes_and_versions_bind_worker_and_readonly_validation(self):
        for schema in ("bronze", "dbo"):
            self.contract["source_schema"] = schema
            self.spark = Spark(self.contract)
            with self.subTest(schema=schema):
                self.execute()
                self.execute(validation=True)
                source_names = {
                    quoted(schema, table["source_table"]) for table in self.contract["tables"]
                }
                opposite = "dbo" if schema == "bronze" else "bronze"
                reads = [event for event in self.spark.events if event[0] == "read"]
                for name in source_names:
                    self.assertEqual(reads.count(("read", name, "3")), 2)
                    self.assertGreaterEqual(
                        sum(event == ("sql", "DESCRIBE HISTORY " + name + " LIMIT 1")
                            for event in self.spark.events), 4,
                    )
                self.assertFalse(any(event[1].startswith(f"`{opposite}`.") for event in reads))
                for event in self.spark.events:
                    if event[0] == "sql":
                        self.assertNotIn(f"`{opposite}`.", event[1])
                self.assertEqual(sum(event[0] == "write" for event in self.spark.events), 2)
                self.assertEqual(self.output[-1]["event"], "silver_postwrite_verified")

    def test_fully_nonnull_fk_orphan_on_later_table_blocks_every_write(self):
        self.source(1).rows[1].update(ParentTenantID=1, ParentID=999)
        self.assert_closed_failure("foreign_key_orphan")
        self.assert_no_writes()
        self.assertEqual(len(self.spark.cached), 2)
        self.assertEqual(sum(e[0] == "unpersist" for e in self.spark.events), 2)

    def test_later_table_count_drift_and_bounded_read_never_write_earlier_table(self):
        self.source(1).rows.append(dict(self.source(1).rows[0], ID=3))
        self.assert_closed_failure("row_count_mismatch")
        self.assert_no_writes()
        self.assertIn(("limit", quoted("dbo", "Source1"), 11), self.spark.events)

    def test_source_row_ceiling_rejects_without_truncating_into_success(self):
        self.source(1).rows *= 10
        self.assert_closed_failure("row_bound_exceeded")
        self.assert_no_writes()

    def test_later_table_complete_schema_drift_blocks_projection_and_all_writes(self):
        for drift in ("extra", "order", "type"):
            self.spark = Spark(self.contract)
            frame = self.source(1)
            if drift == "extra":
                frame.schema.fields.append(field({
                    "name": "Extra", "spark_type": "string", "nullable": True,
                }))
            elif drift == "order":
                frame.schema.fields.reverse()
            elif drift == "type":
                frame.schema.fields[4].dataType = SimpleNamespace(simpleString=lambda: "double")
            with self.subTest(drift=drift):
                self.assert_closed_failure("schema_type_order_drift")
                self.assert_no_writes()

    def test_widened_source_and_target_nullable_metadata_accepts_nonnull_required_values(self):
        for frame in self.spark.frames.values():
            for item in frame.schema.fields:
                item.nullable = True

        def widen_target(frame):
            for item in frame.schema.fields:
                item.nullable = True

        self.spark.corrupt_target = widen_target
        self.execute()
        for table in self.contract["tables"]:
            source = self.spark.frames[quoted("dbo", table["source_table"])]
            target = self.spark.frames[quoted("silver", table["target_table"])]
            self.assertTrue(all(item.nullable for item in source.schema.fields))
            self.assertTrue(all(item.nullable for item in target.schema.fields))
            self.assertEqual(target.rows, source.rows)
        writes = sum(event[0] == "write" for event in self.spark.events)
        self.execute(validation=True)
        self.assertEqual(sum(event[0] == "write" for event in self.spark.events), writes)
        self.assertEqual(self.output[-1]["event"], "silver_postwrite_verified")

    def test_widened_nullable_metadata_does_not_relax_actual_required_values(self):
        self.contract["tables"][1]["columns"][-1]["nullable"] = False
        for location in ("source", "target"):
            self.spark = Spark(self.contract)
            if location == "target":
                self.execute()
            name = quoted("dbo", "Source1") if location == "source" else quoted("silver", "target_1")
            frame = self.spark.frames[name]
            for item in frame.schema.fields:
                item.nullable = True
            frame.rows[1]["AccessToken"] = None
            writes = sum(event[0] == "write" for event in self.spark.events)
            with self.subTest(location=location):
                self.assert_closed_failure("required_value_failed", validation=location == "target")
                self.assertEqual(sum(event[0] == "write" for event in self.spark.events), writes)
                if location == "source":
                    self.assert_no_writes()

    def test_composite_pk_duplicate_null_and_required_values_are_not_repaired(self):
        for defect in ("duplicate", "null_key", "null_required"):
            self.spark = Spark(self.contract)
            if defect == "duplicate":
                self.source(1).rows[1].update(TenantID=1, ID=1)
                reason = "duplicate_primary_key"
            else:
                if defect == "null_required":
                    self.contract["tables"][1]["columns"][4]["nullable"] = False
                    self.spark = Spark(self.contract)
                    self.source(1).rows[1]["Amount"] = None
                else:
                    self.source(1).rows[1]["ID"] = None
                reason = "required_value_failed"
            with self.subTest(defect=defect):
                self.assert_closed_failure(reason)
                self.assert_no_writes()

    def test_string_binary_and_nonfinite_numeric_keys_are_rejected_not_cast(self):
        for kind, bad in (("string", ""), ("string", " \t"), ("binary", b""),
                          ("float", float("nan")), ("double", float("inf")),
                          ("double", -float("inf"))):
            self.contract = runtime_contract(1)
            self.contract["tables"][0]["columns"][1]["spark_type"] = kind
            self.spark = Spark(self.contract)
            self.source(0).rows[0]["ID"] = bad
            self.source(0).rows[1]["ID"] = "ok" if kind == "string" else b"ok" if kind == "binary" else 2.0
            with self.subTest(kind=kind, bad=bad):
                self.assert_closed_failure("invalid_key_or_required_value")
                self.assert_no_writes()

    def test_delta_format_version_and_storage_metadata_fail_closed_before_writes(self):
        for defect, bad in (
            ("format", "parquet"), ("version", 4), ("version", True),
            ("sizeInBytes", -1), ("sizeInBytes", 10_737_418_241),
            ("sizeInBytes", True), ("numFiles", 100_001), ("numFiles", True),
        ):
            self.spark = Spark(self.contract)
            name = quoted("dbo", "Source1")
            if defect == "version":
                self.spark.versions[name] = bad
                reason = "delta_version_drift"
            else:
                self.spark.metadata[name][defect] = bad
                reason = "delta_format_required" if defect == "format" else "delta_storage_bound"
            with self.subTest(defect=defect, bad=bad):
                self.assert_closed_failure(reason)
                self.assert_no_writes()

    def test_binding_bootstrap_collision_and_missing_source_guards_are_nonmutating(self):
        for defect in ("binding", "bootstrap", "schema_collision", "target_collision", "source_missing"):
            self.spark = Spark(self.contract)
            self.context["defaultLakehouseId"] = self.contract["lakehouse_id"]
            if defect == "binding":
                self.context["defaultLakehouseId"] = str(uuid4())
                reason = "runtime_binding_mismatch"
            elif defect == "bootstrap":
                self.spark.schema_exists = False
                reason = "approved_bootstrap_required"
            elif defect == "schema_collision":
                self.spark.listed_targets = [SimpleNamespace(name="unrelated")]
                reason = "target_schema_collision"
            elif defect == "target_collision":
                self.spark.frames[quoted("silver", "target_1")] = self.source(1)
                reason = "target_already_exists"
            else:
                del self.spark.frames[quoted("dbo", "Source1")]
                reason = "source_missing"
            with self.subTest(defect=defect):
                before = set(self.spark.frames)
                self.assert_closed_failure(reason)
                self.assertFalse([e for e in self.spark.events if e[0] == "write"])
                self.assertEqual(before, set(self.spark.frames))
                if defect != "source_missing":
                    self.assertFalse([e for e in self.spark.events if e[0] == "read"])

    def test_source_head_drift_between_preflight_and_write_blocks_every_write(self):
        calls = Counter()

        def head(name):
            calls[name] += 1
            return 4 if name == quoted("dbo", "Source1") and calls[name] == 2 else self.spark.versions[name]

        self.spark.history_hook = head
        self.assert_closed_failure("delta_version_drift")
        self.assert_no_writes()

    def test_target_collision_during_preflight_recheck_never_overwrites(self):
        calls = Counter()

        def exists(name):
            calls[name] += 1
            if name == quoted("silver", "target_1") and calls[name] == 2:
                return True
            return name in self.spark.frames

        self.spark.exists_hook = exists
        self.assert_closed_failure("target_already_exists")
        self.assert_no_writes()

    def test_deadline_failure_before_preflight_is_not_permission_to_mutate(self):
        with patch("time.monotonic", side_effect=[0.0, 61.0]):
            self.assert_closed_failure("deadline_exceeded")
        self.assert_no_writes()

    def test_invalid_batch_burns_attempt_and_same_session_cannot_retry(self):
        self.batch = "not-a-batch"
        self.assert_closed_failure("invalid_batch_id")
        self.assert_no_writes()
        with self.assertRaisesRegex(ValueError, "^attempt_already_burned$"):
            self.namespace["run_silver"](self.spark, self.contract, str(uuid4()))
        self.assert_no_writes()

    def test_composite_primary_key_allows_repeated_individual_components(self):
        for index in range(2):
            self.source(index).rows[1].update(TenantID=2, ID=1)
        self.execute()
        self.assertEqual(sum(event[0] == "write" for event in self.spark.events), 2)
        self.assertEqual(self.spark.frames[quoted("silver", "target_1")].rows, self.source(1).rows)

    def test_nullable_declared_primary_key_still_requires_nonnull_values(self):
        self.contract["tables"][1]["columns"][1]["nullable"] = True
        self.spark = Spark(self.contract)
        self.source(1).rows[1]["ID"] = None
        self.assert_closed_failure("required_value_failed")
        self.assert_no_writes()

    def test_declared_empty_sources_remain_empty_and_do_not_gain_lineage_or_rows(self):
        for table in self.contract["tables"]:
            table["expected_rows"] = 0
        self.spark = Spark(self.contract)
        self.source(0).rows.clear()
        self.source(1).rows.clear()
        self.execute()
        for table in self.contract["tables"]:
            target = self.spark.frames[quoted("silver", table["target_table"])]
            self.assertEqual(target.rows, [])
            self.assertEqual(target.columns, table["columns"])

    def test_deadline_expiring_after_all_source_validation_still_blocks_first_write(self):
        def clock():
            histories = sum(event[0] == "sql" and event[1].startswith("DESCRIBE HISTORY ")
                            for event in self.spark.events)
            return 61.0 if histories >= 4 else 0.0

        with patch("time.monotonic", side_effect=clock):
            self.assert_closed_failure("deadline_exceeded")
        self.assert_no_writes()
        self.assertEqual(len(self.spark.cached), 2)

    def test_runtime_rechecks_all_three_same_lakehouse_context_ids(self):
        for key in self.context:
            original = self.context[key]
            self.context[key] = str(uuid4())
            self.spark = Spark(self.contract)
            with self.subTest(key=key):
                self.assert_closed_failure("runtime_binding_mismatch")
                self.assert_no_writes()
                self.assertFalse([event for event in self.spark.events if event[0] == "read"])
            self.context[key] = original

    def test_later_write_failure_keeps_partial_state_without_retry_or_secret_leak(self):
        self.spark.write_failure = quoted("silver", "target_1")
        self.assert_closed_failure("partial_write_blocked_manual")
        writes = [event for event in self.spark.events if event[0] == "write"]
        self.assertEqual([event[1] for event in writes],
                         [quoted("silver", "target_0"), quoted("silver", "target_1")])
        self.assertIn(quoted("silver", "target_0"), self.spark.frames)
        self.assertNotIn(quoted("silver", "target_1"), self.spark.frames)
        self.assertEqual(self.output[-1], {"event": "silver_blocked_manual", "phase": "write"})
        self.assertNotIn("SYNTHETIC_PRIVATE", json.dumps(self.output))
        with self.assertRaisesRegex(ValueError, "^attempt_already_burned$"):
            self.namespace["run_silver"](self.spark, self.contract, str(uuid4()))
        self.assertEqual(sum(event[0] == "write" for event in self.spark.events), 2)

    def test_postwrite_value_corruption_is_not_success_or_automatic_repair(self):
        self.spark.corrupt_target = lambda frame: frame.rows[0].update(AccessToken="CORRUPTED_SYNTHETIC")
        self.assert_closed_failure("target_bronze_inequality")
        self.assertEqual(sum(event[0] == "write" for event in self.spark.events), 2)
        self.assertFalse(any(event["event"] == "silver_postwrite_verified" for event in self.output))
        self.assertEqual(self.output[-1]["phase"], "postwrite")

    def test_independent_validation_reads_existing_targets_without_write_or_sql_fidelity_claim(self):
        self.execute()
        before = len(self.spark.events)
        self.assertEqual(len(self.exits), 1)
        self.execute(validation=True)
        later = self.spark.events[before:]
        self.assertFalse([event for event in later if event[0] == "write"])
        self.assertEqual(self.output[-1]["original_sql_fidelity"], "unproven")
        self.assertTrue(all(event[1].startswith("DESCRIBE ") for event in later if event[0] == "sql"))
        self.assertEqual(len(self.exits), 2)
        self.assertEqual(self.exits[-1], {
            "schema_version": 1, "status": "validation_returned", "stage": "validation",
            "batch_id": self.batch, "table_count": len(self.contract["tables"]),
            "validation_result": self.output[-1],
            "original_sql_fidelity": "unproven", "native_grant_claim": False,
        })
        self.assertIs(self.namespace["_FDOS_EXIT_RESULT"]["validation_result"],
                      self.namespace["_FDOS_WORKER_RESULT"])

    def test_notebook_exit_control_flow_is_outside_fixed_worker_error_handler(self):
        class SyntheticNotebookExit(Exception):
            pass

        ordinary_modules = self.modules

        def exit_notebook(value):
            raise SyntheticNotebookExit()

        def modules():
            result = ordinary_modules()
            result["notebookutils"].notebook.exit = exit_notebook
            return result

        with patch.object(self, "modules", side_effect=modules), \
             self.assertRaises(SyntheticNotebookExit):
            self.execute()
        self.assertEqual(self.output[-1]["event"], "silver_postwrite_verified")
        self.assertFalse(any(event["event"] == "silver_blocked_manual" for event in self.output))
        self.assertEqual(sum(event[0] == "write" for event in self.spark.events),
                         len(self.contract["tables"]))

    def test_independent_validation_rejects_missing_extra_rows_and_changed_values_without_adoption(self):
        for defect in ("missing", "extra_rows", "changed_value", "target_version"):
            self.spark = Spark(self.contract)
            self.execute()
            target = quoted("silver", "target_1")
            if defect == "missing":
                del self.spark.frames[target]
                reason = "target_missing"
            elif defect == "extra_rows":
                self.spark.frames[target].rows.append(dict(self.spark.frames[target].rows[0], ID=3))
                reason = "row_count_mismatch"
            elif defect == "changed_value":
                self.spark.frames[target].rows[0]["PasswordHash"] = b"CORRUPTED_SYNTHETIC"
                reason = "target_bronze_inequality"
            else:
                self.spark.versions[target] = 1
                reason = "delta_version_drift"
            with self.subTest(defect=defect):
                prior = sum(event[0] == "write" for event in self.spark.events)
                self.assert_closed_failure(reason, validation=True)
                self.assertEqual(sum(event[0] == "write" for event in self.spark.events), prior)


if __name__ == "__main__":
    unittest.main()
