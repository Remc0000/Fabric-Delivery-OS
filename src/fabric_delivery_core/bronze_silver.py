"""Offline DEV Bronze-to-Silver compiler. No SDK, Spark, CLI or execution dispatch."""

from __future__ import annotations

import ast
import base64
from dataclasses import dataclass
from importlib import resources
import json
import os
from pathlib import Path, PureWindowsPath
import stat

from .authorization import _canonical, sha256_digest
from .preflight import OfflineCheck, OfflineReport, _invalid_constant, _read, _unique
from .silver_runtime import SilverViolation, validate_silver_contract


def _local_path(value: str | Path) -> Path:
    """Only ordinary absolute D: paths in this Windows-only bounded slice."""
    try:
        windows = PureWindowsPath(value)
        if (
            windows.drive.upper() != "D:" or windows.root != "\\"
            or any(":" in part for part in windows.parts[1:])
            or ".." in windows.parts or str(windows).startswith("\\\\")
        ):
            raise SilverViolation("ordinary_d_local_path_required")
        path = Path(value)
        for candidate in (path, *path.parents):
            if candidate.exists() or candidate.is_symlink():
                info = candidate.lstat()
                if (
                    stat.S_ISLNK(info.st_mode)
                    or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
                ):
                    raise SilverViolation("ordinary_d_local_path_required")
        return path
    except (TypeError, OSError):
        raise SilverViolation("ordinary_d_local_path_required") from None


@dataclass(frozen=True)
class BronzeSilverContract:
    """Strict JSON wrapper; proposals are not authenticated live observations."""

    canonical_json: str

    @classmethod
    def from_json(cls, value: str) -> BronzeSilverContract:
        try:
            data = json.loads(value, object_pairs_hook=_unique, parse_constant=_invalid_constant)
            validated = validate_silver_contract(data)
            return cls(_canonical(validated))
        except SilverViolation:
            raise
        except (ValueError, TypeError, RecursionError, OverflowError):
            raise SilverViolation("invalid_contract_json") from None

    @property
    def digest(self) -> str:
        return sha256_digest(self.canonical_json.encode("utf-8"))


def _artifacts(contract: BronzeSilverContract, raw: bytes) -> dict[str, bytes]:
    config = json.loads(contract.canonical_json)
    runtime = resources.files("fabric_delivery_core").joinpath("silver_runtime.py").read_bytes()
    runtime_text = runtime.decode("utf-8")
    # The validation artifact exposes no mutating entrypoint, even as a definition.
    worker_node = next(node for node in ast.parse(runtime_text).body
                       if isinstance(node, ast.FunctionDef) and node.name == "run_silver")
    lines = runtime_text.splitlines(keepends=True)
    validation_runtime = "".join(lines[:worker_node.lineno - 1] + lines[worker_node.end_lineno:])

    def notebook_artifacts(entrypoint: str, suffix: str, display_name: str) -> dict[str, bytes]:
        # Only the two fixed entrypoints above are used. Their exceptions propagate:
        # no finally/None fallback can turn a failed or partial job into an exit.
        execution = (
            "_FDOS_EXIT_BATCH_ID = fdos_batch_id\n"
            "_FDOS_EXIT_TABLE_COUNT = len(CONFIG['tables'])\n"
            "_FDOS_WORKER_RESULT = " + entrypoint
            + "(spark, CONFIG, _FDOS_EXIT_BATCH_ID)\n"
            "_require(type(_FDOS_EXIT_BATCH_ID) is str, 'notebook_exit_binding_invalid')\n"
            "_FDOS_EXIT_BATCH = UUID(_FDOS_EXIT_BATCH_ID)\n"
            "_require(str(_FDOS_EXIT_BATCH) == _FDOS_EXIT_BATCH_ID"
            " and _FDOS_EXIT_BATCH.version == 4, 'notebook_exit_binding_invalid')\n"
            "_require(type(_FDOS_EXIT_TABLE_COUNT) is int"
            " and 1 <= _FDOS_EXIT_TABLE_COUNT <= 10, 'notebook_exit_count_invalid')\n"
        )
        if entrypoint == "run_silver":
            execution += (
                "_require(_FDOS_WORKER_RESULT is None, 'notebook_load_return_invalid')\n"
                "_FDOS_EXIT_RESULT = {\n"
                "    'schema_version': 1, 'status': 'worker_returned', 'stage': 'load',\n"
                "    'batch_id': _FDOS_EXIT_BATCH_ID, 'table_count': _FDOS_EXIT_TABLE_COUNT,\n"
                "    'independent_validation_required': True,\n"
                "    'original_sql_fidelity': 'unproven', 'native_grant_claim': False,\n"
                "}\n"
            )
        else:
            execution += (
                "_require(type(_FDOS_WORKER_RESULT) is dict"
                " and set(_FDOS_WORKER_RESULT) == "
                "{'event', 'table_count', 'original_sql_fidelity'}"
                " and type(_FDOS_WORKER_RESULT['event']) is str"
                " and _FDOS_WORKER_RESULT['event'] == 'silver_postwrite_verified'"
                " and type(_FDOS_WORKER_RESULT['table_count']) is int"
                " and _FDOS_WORKER_RESULT['table_count'] == _FDOS_EXIT_TABLE_COUNT"
                " and type(_FDOS_WORKER_RESULT['original_sql_fidelity']) is str"
                " and _FDOS_WORKER_RESULT['original_sql_fidelity'] == 'unproven',"
                " 'notebook_validation_return_invalid')\n"
                "_FDOS_EXIT_RESULT = {\n"
                "    'schema_version': 1, 'status': 'validation_returned', 'stage': 'validation',\n"
                "    'batch_id': _FDOS_EXIT_BATCH_ID, 'table_count': _FDOS_EXIT_TABLE_COUNT,\n"
                "    'validation_result': _FDOS_WORKER_RESULT,\n"
                "    'original_sql_fidelity': 'unproven', 'native_grant_claim': False,\n"
                "}\n"
            )
        execution += (
            "_FDOS_EXIT_JSON = json.dumps(_FDOS_EXIT_RESULT, sort_keys=True,"
            " separators=(',', ':'), ensure_ascii=True, allow_nan=False)\n"
            "_require(len(_FDOS_EXIT_JSON.encode('utf-8')) <= 1024,"
            " 'notebook_exit_byte_limit')\n"
            "import notebookutils\n"
            "notebookutils.notebook.exit(_FDOS_EXIT_JSON)\n"
        )
        sources = (
            ("parameters", "fdos_batch_id = None\n", {"tags": ["parameters"]}),
            ("configuration", "import json\nCONFIG = json.loads(" + repr(contract.canonical_json)
             + ")\n", {}),
            ("worker", runtime_text if entrypoint == "run_silver" else validation_runtime, {}),
            ("execution", execution, {}),
        )
        notebook = _canonical({
            "nbformat": 4, "nbformat_minor": 5,
            "cells": [
                {"id": name, "cell_type": "code", "metadata": metadata, "outputs": [],
                 "execution_count": None, "source": source.splitlines(keepends=True)}
                for name, source, metadata in sources
            ],
            "metadata": {
                "kernel_info": {"name": "synapse_pyspark"},
                "language_info": {"name": "python"},
                "dependencies": {"lakehouse": {
                    "default_lakehouse": config["lakehouse_id"],
                    "default_lakehouse_workspace_id": config["workspace_id"],
                }},
            },
        }).encode("utf-8")
        payload = _canonical({
            "displayName": display_name, "type": "Notebook",
            "definition": {"format": "ipynb", "parts": [{
                "path": "notebook-content.ipynb", "payloadType": "InlineBase64",
                "payload": base64.b64encode(notebook).decode("ascii"),
            }]},
        }).encode("utf-8")
        return {"development" + suffix + ".notebook.ipynb": notebook,
                "development" + suffix + ".create.json": payload}

    binding = {key: config[key] for key in ("workspace_id", "lakehouse_id")}
    binding.update(environment="dev", schema="silver")
    bootstrap = _canonical({
        "schema_version": 1, "module": "silver_schema_bootstrap_plan",
        "binding": binding, "execution_enabled": False,
        "required_effect": "create_schema", "required_prior_state": "absent",
        "statement_file": "silver.bootstrap.sql",
        "contract_digest": contract.digest,
        "accept_existing_schema": False,
        "operator_requirements": [
            "separate_exact_human_authorization", "verify_schema_enabled_binding",
            "verify_silver_schema_absent", "execute_once_no_retry",
            "retain_private_bootstrap_receipt", "block_unknown_or_partial_state",
        ],
    }).encode("utf-8")
    artifacts = {
        "contract.json": raw,
        "silver.worker.py": runtime,
        "silver.bootstrap.plan.json": bootstrap,
        "silver.bootstrap.sql": b"CREATE SCHEMA `silver`;\n",
    }
    artifacts.update(notebook_artifacts("run_silver", "", config["notebook_name"]))
    # A fixed bounded suffix is metadata only; it is not an inferred resource mapping.
    artifacts.update(notebook_artifacts(
        "validate_silver", ".validation", config["notebook_name"][:117] + " Validation",
    ))
    return artifacts


def _write_new(path: Path, value: bytes) -> None:
    with path.open("xb") as stream:
        stream.write(value)
        stream.flush()
        os.fsync(stream.fileno())


def compile_bronze_silver(
    contract_path: str | Path, output_directory: str | Path,
) -> OfflineReport:
    """Validate and freeze only a new private release; return an input-free report.

    Failed exports remain unusable and are never removed, retried or adopted.
    The caller owns private ACLs/storage and must not publish private releases.
    No effects beyond new local artifact files are possible through this API.
    """
    try:
        source = _local_path(contract_path)
        output = _local_path(output_directory)
        # Reuse the bounded strict-UTF8 repository reader; preserve the exact input bytes.
        text = _read(source)
        raw = text.encode("utf-8")
        contract = BronzeSilverContract.from_json(text)
        artifacts = _artifacts(contract, raw)
        output.mkdir(mode=0o700)
        for name, value in artifacts.items():
            _write_new(output / name, value)
        release = _canonical({
            "schema_version": 1, "module": "bronze_silver_create_only",
            "release_scope": "development_only", "promotion_supported": False,
            "contract_digest": contract.digest, "execution_enabled": False,
            "metadata_basis": "supplied_proposal_not_live_verified",
            "original_sql_fidelity": "unproven",
            "required_separate_effects": [
                "create_schema", "deploy_definitions", "read_bronze", "create_table", "load_data",
            ],
            "batch_parameter": "fdos_batch_id",
            "fresh_batch_enforcement": "trusted_operator_required",
            "multi_table_atomic": False,
            "files": [{"path": name, "digest": sha256_digest(value)}
                      for name, value in artifacts.items()],
        }).encode("utf-8")
        pending = output / ".release.pending.json"
        _write_new(pending, release)
        # Same no-replacement hard-link publication pattern as SQL-to-Bronze.
        os.link(pending, output / "release.json")
        pending.unlink()
    except SilverViolation:
        raise
    except FileExistsError:
        raise SilverViolation("release_exists_or_unusable") from None
    except OSError:
        raise SilverViolation("private_release_io_failed") from None
    except (ValueError, TypeError, RecursionError, OverflowError):
        raise SilverViolation("invalid_contract_json") from None
    return OfflineReport((OfflineCheck(
        "bronze_silver_release", "ready", "compiled_not_deployed",
    ),))
