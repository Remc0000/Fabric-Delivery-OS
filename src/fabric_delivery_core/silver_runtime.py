"""Frozen notebook source, not a dispatcher. Spark imports occur only in the worker."""

import copy
import json
import re
import time
from uuid import UUID


class SilverViolation(ValueError):
    """A closed reason code; never attach metadata, platform errors or row values."""


def _require(condition, reason):
    if not condition:
        raise SilverViolation(reason)


def _keys(value, names):
    _require(type(value) is dict and set(value) == set(names), "invalid_contract_keys")


def _integer(value, lower, upper):
    _require(type(value) is int and lower <= value <= upper, "invalid_finite_bound")


def _name(value):
    _require(
        type(value) is str and re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,127}", value) is not None,
        "unsupported_identifier",
    )


def _identifier(value):
    _require(type(value) is str, "invalid_binding")
    try:
        parsed = UUID(value)
    except ValueError:
        raise SilverViolation("invalid_binding") from None
    _require(str(parsed) == value and parsed.int != 0, "invalid_binding")


def _column_list(value, columns):
    _require(
        type(value) is list and 1 <= len(value) <= len(columns)
        and all(type(name) is str and name in columns for name in value)
        and len(set(value)) == len(value),
        "invalid_key_columns",
    )


def validate_silver_contract(value):
    """Validate a closed metadata-only v1 proposal; no metadata is discovered."""
    _keys(value, (
        "schema_version", "environment", "workspace_id", "lakehouse_id",
        "source_schema", "target_schema", "notebook_name", "max_runtime_seconds",
        "tables", "foreign_keys",
    ))
    _require(type(value["schema_version"]) is int and value["schema_version"] == 1,
             "unsupported_contract_version")
    _require(value["environment"] == "dev", "development_only")
    _identifier(value["workspace_id"])
    _identifier(value["lakehouse_id"])
    _require(value["source_schema"] in ("bronze", "dbo") and value["target_schema"] == "silver",
             "schema_enabled_binding_required")
    _integer(value["max_runtime_seconds"], 1, 1800)
    _require(
        type(value["notebook_name"]) is str
        and re.fullmatch(r"[A-Za-z][A-Za-z0-9 _-]{0,127}", value["notebook_name"]) is not None,
        "unsupported_notebook_name",
    )
    tables = value["tables"]
    _require(type(tables) is list and 1 <= len(tables) <= 10, "bounded_table_array_required")
    sources, targets = {}, set()
    scalar_types = {
        "boolean", "tinyint", "smallint", "int", "bigint", "float", "double",
        "string", "binary", "date", "timestamp",
    }
    for table in tables:
        _keys(table, ("source_table", "target_table", "source_version", "expected_rows",
                      "max_rows", "columns", "primary_key"))
        _name(table["source_table"])
        _name(table["target_table"])
        _require(
            table["source_table"].casefold() not in sources
            and table["target_table"].casefold() not in targets,
            "ambiguous_table_mapping",
        )
        sources[table["source_table"].casefold()] = table
        targets.add(table["target_table"].casefold())
        _integer(table["max_rows"], 1, 10_000_000)
        _integer(table["source_version"], 0, 2_147_483_647)
        _integer(table["expected_rows"], 0, table["max_rows"])
        columns = table["columns"]
        _require(type(columns) is list and 1 <= len(columns) <= 1024,
                 "invalid_column_projection")
        names = {}
        for column in columns:
            _keys(column, ("name", "spark_type", "nullable"))
            _name(column["name"])
            _require(column["name"].casefold() not in names, "ambiguous_columns")
            names[column["name"].casefold()] = column
            kind = column["spark_type"]
            _require(type(kind) is str, "unsupported_spark_type")
            if kind not in scalar_types:
                match = re.fullmatch(r"decimal\(([1-9][0-9]?),((?:0|[1-9][0-9]?))\)", kind)
                _require(
                    match is not None and 0 <= int(match[2]) <= int(match[1]) <= 38,
                    "unsupported_spark_type",
                )
            _require(type(column["nullable"]) is bool, "invalid_required_values")
        exact_columns = {column["name"]: column for column in columns}
        _column_list(table["primary_key"], exact_columns)
    relationships = value["foreign_keys"]
    _require(type(relationships) is list and len(relationships) <= 100,
             "relationship_bound_exceeded")
    seen = set()
    for fk in relationships:
        _keys(fk, ("table", "columns", "referenced_table", "referenced_columns"))
        _name(fk["table"])
        _name(fk["referenced_table"])
        table = sources.get(fk["table"].casefold())
        parent = sources.get(fk["referenced_table"].casefold())
        _require(table is not None and table["source_table"] == fk["table"]
                 and parent is not None and parent["source_table"] == fk["referenced_table"],
                 "invalid_relationship_target")
        exact_columns = {column["name"]: column for column in table["columns"]}
        _column_list(fk["columns"], exact_columns)
        parent_columns = {column["name"]: column for column in parent["columns"]}
        _column_list(fk["referenced_columns"], parent_columns)
        _require(
            fk["referenced_columns"] == parent["primary_key"]
            and len(fk["columns"]) == len(fk["referenced_columns"])
            and all(exact_columns[child]["spark_type"] == parent_columns[other]["spark_type"]
                    for child, other in zip(fk["columns"], fk["referenced_columns"])),
            "invalid_relationship_definition",
        )
        signature = (fk["table"], tuple(fk["columns"]), fk["referenced_table"])
        _require(signature not in seen, "duplicate_relationship")
        seen.add(signature)
    return copy.deepcopy(value)


def _q(name):
    return "`" + name + "`"


def _table_name(schema, table):
    return _q(schema) + "." + _q(table)


def _schema(frame, table):
    # Contract nullable is a value policy, not Spark metadata. Delta readers
    # may widen StructField.nullable even when every stored value is non-null.
    # _validate_rows enforces the policy on both source and independent target reads.
    actual = [(field.name, field.dataType.simpleString())
              for field in frame.schema.fields]
    expected = [(column["name"], column["spark_type"])
                for column in table["columns"]]
    _require(actual == expected, "schema_type_order_drift")


def _any(frame, checkpoint):
    # Only a scalar count returns to Python; never collect/display source rows.
    checkpoint()
    result = frame.limit(1).count() != 0
    checkpoint()
    return result


def _validate_rows(frame, table, functions, checkpoint):
    F = functions
    checkpoint()
    count = frame.count()
    checkpoint()
    _require(count <= table["max_rows"], "row_bound_exceeded")
    _require(count == table["expected_rows"], "row_count_mismatch")
    key_columns = set(table["primary_key"])
    for column in table["columns"]:
        expression = F.col(_q(column["name"]))
        if not column["nullable"] or column["name"] in key_columns:
            _require(not _any(frame.filter(expression.isNull()), checkpoint), "required_value_failed")
        if column["name"] in key_columns and column["spark_type"] in ("string", "binary"):
            blank = expression.rlike(r"^\s*$") if column["spark_type"] == "string" else (
                F.length(expression) == 0
            )
            _require(not _any(frame.filter(blank), checkpoint), "invalid_key_or_required_value")
        if column["name"] in key_columns and column["spark_type"] in ("float", "double"):
            _require(not _any(frame.filter(
                F.isnan(expression) | (F.abs(expression) == float("inf"))
            ), checkpoint), "invalid_key_or_required_value")
    # No deduplication: duplicate groups cause rejection of the entire batch.
    keys = [F.col(_q(name)).alias("key_" + str(i))
            for i, name in enumerate(table["primary_key"])]
    projected = frame.select(*keys)
    _require(not _any(projected.groupBy(*[
        "key_" + str(i) for i in range(len(keys))
    ]).count().filter(F.col("count") > 1), checkpoint),
             "duplicate_primary_key")
    return count


def _validate_relationships(frames, tables, relationships, functions, checkpoint):
    F = functions
    for fk in relationships:
        checkpoint()
        index = next(i for i, table in enumerate(tables) if table["source_table"] == fk["table"])
        frame = frames[index]
        nulls = [F.col(_q(name)).isNull() for name in fk["columns"]]
        any_null = nulls[0]
        for expression in nulls[1:]:
            any_null = any_null | expression
        # SQL MATCH SIMPLE: a tuple with ANY null is exempt only from this check.
        # The actual frame is never filtered for the target write.
        parent_index = next(i for i, parent in enumerate(tables)
                            if parent["source_table"] == fk["referenced_table"])
        child = frame.filter(~any_null).select(*[
            F.col(_q(name)).alias("key_" + str(i)) for i, name in enumerate(fk["columns"])
        ])
        parent = frames[parent_index].select(*[
            F.col(_q(name)).alias("key_" + str(i))
            for i, name in enumerate(fk["referenced_columns"])
        ])
        _require(
            not _any(child.join(parent, ["key_" + str(i) for i in range(len(nulls))],
                                "left_anti"), checkpoint),
            "foreign_key_orphan",
        )
        checkpoint()


def _delta_metadata(spark, name, version):
    detail = spark.sql("DESCRIBE DETAIL " + name).select(
        "format", "sizeInBytes", "numFiles"
    ).limit(2).collect()
    _require(len(detail) == 1 and detail[0]["format"] == "delta", "delta_format_required")
    for key, ceiling in (("sizeInBytes", 10_737_418_240), ("numFiles", 100_000)):
        actual = detail[0][key]
        _require(type(actual) is int and 0 <= actual <= ceiling, "delta_storage_bound")
    history = spark.sql("DESCRIBE HISTORY " + name + " LIMIT 1").select("version").limit(2).collect()
    _require(len(history) == 1 and type(history[0]["version"]) is int
             and history[0]["version"] == version, "delta_version_drift")


def _bounded_read(spark, name, version, table, storage):
    raw = spark.read.format("delta").option("versionAsOf", str(version)).table(name)
    # Inspect the complete pinned schema before projection so extra columns also fail.
    _schema(raw, table)
    return raw.select(*[_q(column["name"]) for column in table["columns"]]).limit(
        table["max_rows"] + 1
    ).persist(storage)


def _context_and_deadline(config, batch_id):
    _require(type(batch_id) is str, "invalid_batch_id")
    try:
        batch = UUID(batch_id)
    except ValueError:
        raise SilverViolation("invalid_batch_id") from None
    _require(str(batch) == batch_id and batch.version == 4, "invalid_batch_id")
    import notebookutils

    context = notebookutils.runtime.context
    _require(
        context["currentWorkspaceId"] == config["workspace_id"]
        and context["defaultLakehouseWorkspaceId"] == config["workspace_id"]
        and context["defaultLakehouseId"] == config["lakehouse_id"],
        "runtime_binding_mismatch",
    )
    deadline = time.monotonic() + config["max_runtime_seconds"]

    def checkpoint():
        _require(time.monotonic() < deadline, "deadline_exceeded")

    return checkpoint


def _sources(spark, config, frames, F, storage, checkpoint):
    for table in config["tables"]:
        checkpoint()
        source = _table_name(config["source_schema"], table["source_table"])
        _require(spark.catalog.tableExists(source), "source_missing")
        _delta_metadata(spark, source, table["source_version"])
        frame = _bounded_read(spark, source, table["source_version"], table, storage)
        frames.append(frame)
        _validate_rows(frame, table, F, checkpoint)
        checkpoint()
    _validate_relationships(frames, config["tables"], config["foreign_keys"], F, checkpoint)


def _source_heads(spark, config, checkpoint):
    for table in config["tables"]:
        checkpoint()
        _delta_metadata(spark, _table_name(config["source_schema"], table["source_table"]),
                        table["source_version"])
        checkpoint()


def _postwrite(spark, config, sources, targets, F, storage, checkpoint):
    for index, table in enumerate(config["tables"]):
        checkpoint()
        target = _table_name("silver", table["target_table"])
        _require(spark.catalog.tableExists(target), "target_missing")
        _delta_metadata(spark, target, 0)
        frame = _bounded_read(spark, target, 0, table, storage)
        targets.append(frame)
        _validate_rows(frame, table, F, checkpoint)
        _require(not _any(frame.exceptAll(sources[index]), checkpoint)
                 and not _any(sources[index].exceptAll(frame), checkpoint), "target_bronze_inequality")
        checkpoint()
    _validate_relationships(targets, config["tables"], config["foreign_keys"], F, checkpoint)
    _source_heads(spark, config, checkpoint)
    for table in config["tables"]:
        checkpoint()
        _delta_metadata(spark, _table_name("silver", table["target_table"]), 0)
        checkpoint()
    result = {
        "event": "silver_postwrite_verified", "table_count": len(config["tables"]),
        "original_sql_fidelity": "unproven",
    }
    print(json.dumps(result), flush=True)
    return result


def _cleanup(frames):
    for frame in frames:
        try:
            frame.unpersist()
        except Exception:
            pass  # Cache cleanup is not rollback and never modifies Delta tables.


def run_silver(spark, configuration, batch_id):
    """Fixed worker for later separately approved execution, never authorization.

    Trusted operator prerequisites: exact artifact bytes, schema-enabled binding,
    original absent-schema baseline and bootstrap receipt, exclusive execution
    and never-used batch. UUID syntax alone cannot prove cross-session freshness.
    """
    _require(not globals().get("_FDOS_SILVER_ATTEMPTED", False), "attempt_already_burned")
    globals()["_FDOS_SILVER_ATTEMPTED"] = True
    frames, targets = [], []
    phase = "preflight"
    try:
        config = validate_silver_contract(configuration)
        checkpoint = _context_and_deadline(config, batch_id)
        from pyspark import StorageLevel
        from pyspark.sql import functions as F

        # No schema DDL: require the separately authorized bootstrap's empty schema.
        _require(spark.catalog.databaseExists("silver"), "approved_bootstrap_required")
        _require(not any(spark.catalog.listTables("silver")), "target_schema_collision")
        for table in config["tables"]:
            checkpoint()
            _require(not spark.catalog.tableExists(_table_name("silver", table["target_table"])),
                     "target_already_exists")
        _sources(spark, config, frames, F, StorageLevel.DISK_ONLY, checkpoint)
        _source_heads(spark, config, checkpoint)
        for table in config["tables"]:
            checkpoint()
            _require(not spark.catalog.tableExists(_table_name("silver", table["target_table"])),
                     "target_already_exists")
        _require(not any(spark.catalog.listTables("silver")), "target_schema_collision")
        checkpoint()
        phase = "write"
        for index, table in enumerate(config["tables"]):
            checkpoint()
            _delta_metadata(spark, _table_name(config["source_schema"], table["source_table"]),
                            table["source_version"])
            _require(not spark.catalog.tableExists(_table_name("silver", table["target_table"])),
                     "target_already_exists")
            print(json.dumps({"event": "silver_write_started", "table_index": index}), flush=True)
            frames[index].write.format("delta").mode("errorifexists").saveAsTable(
                _table_name("silver", table["target_table"])
            )
            print(json.dumps({"event": "silver_table_created", "table_index": index}), flush=True)
            checkpoint()
        phase = "postwrite"
        _postwrite(spark, config, frames, targets, F, StorageLevel.DISK_ONLY, checkpoint)
    except SilverViolation:
        print(json.dumps({"event": "silver_blocked_manual", "phase": phase}), flush=True)
        raise
    except Exception:
        # Platform exceptions can include endpoint names and values; do not propagate them.
        print(json.dumps({"event": "silver_blocked_manual", "phase": phase}), flush=True)
        raise SilverViolation({
            "preflight": "preflight_failed", "write": "partial_write_blocked_manual",
            "postwrite": "postwrite_blocked_manual",
        }[phase]) from None
    finally:
        _cleanup(targets + frames)


def validate_silver(spark, configuration, batch_id):
    """Independent read-only bounded verification; never adopts or resumes output.

    Equality is only to declared pinned Bronze. No original SQL-source fidelity
    or target execution provenance is established by this read-only notebook.
    """
    frames, targets = [], []
    try:
        config = validate_silver_contract(configuration)
        checkpoint = _context_and_deadline(config, batch_id)
        from pyspark import StorageLevel
        from pyspark.sql import functions as F

        _require(spark.catalog.databaseExists("silver"), "target_missing")
        _sources(spark, config, frames, F, StorageLevel.DISK_ONLY, checkpoint)
        return _postwrite(spark, config, frames, targets, F, StorageLevel.DISK_ONLY, checkpoint)
    except SilverViolation:
        raise
    except Exception:
        raise SilverViolation("validation_blocked_manual") from None
    finally:
        _cleanup(targets + frames)
