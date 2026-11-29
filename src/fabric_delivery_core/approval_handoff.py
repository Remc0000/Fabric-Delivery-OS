"""Trusted source-only handoff of an ALREADY externally authorized grant.

No JSON/CLI grant intake, issuer, authorization registration, worker or listener
exists here. The installation must authenticate the issuer and all private
inputs externally; a Python callback or object cannot establish that trust.
"""

from __future__ import annotations

from dataclasses import asdict

from .approval_broker import (
    ApprovalBrokerDenied, SQLiteApprovalBrokerStore, _canonical, _file_identity,
    _local_path, _uuid,
)
from .authorization import ApprovalBinding, ExecutionReceipt, _timestamp, sha256_digest
from .dispatch import DispatchProfile
from .registry_dispatch import SQLiteRegistryDispatchStore
from .request_registry import RegistryRequest


def _files(store: SQLiteApprovalBrokerStore, coordinator: SQLiteRegistryDispatchStore) -> None:
    if coordinator.registry is not store.registry:
        raise ApprovalBrokerDenied("broker_coordinator_mismatch")
    store._check_identities()
    coordinator._check_identities()
    paths = (store.path, coordinator.path, coordinator.authorization.path,
             coordinator.spend.path, store.registry.path)
    identities = tuple(_file_identity(_local_path(path)) for path in paths)
    if len(set(paths)) != 5 or len(set(identities)) != 5:
        raise ApprovalBrokerDenied("broker_files_aliased")
    if len({identity[0] for identity in identities}) != 1:
        raise ApprovalBrokerDenied("broker_filesystem_mismatch")
    # Read-only validations of all four existing supported ledger schemas.
    # The broker file is NEVER attached to this coordinator transaction.
    with coordinator._transaction():
        pass


def enqueue_external_approval(
    store: SQLiteApprovalBrokerStore, current: RegistryRequest,
    approval: ApprovalBinding, profile: DispatchProfile,
    coordinator: SQLiteRegistryDispatchStore,
) -> ExecutionReceipt:
    """Persist intent, enqueue once through the four-ledger owner, persist receipt.

    ``approved_at`` is supplied by the external issuer, never inferred from API
    observation time. The coordinator verifies its actual existing authorized
    row and atomically consumes/reserves/prepares READY work; no worker is called.
    Post-intent failure/uncertain commit is UNKNOWN, without retry or refund.
    """
    if (
        type(store) is not SQLiteApprovalBrokerStore or type(current) is not RegistryRequest
        or type(approval) is not ApprovalBinding or type(profile) is not DispatchProfile
        or type(coordinator) is not SQLiteRegistryDispatchStore
    ):
        raise ApprovalBrokerDenied("broker_invalid_inputs")
    try:
        coordinator._inputs(current, approval, profile)
        _files(store, coordinator)
        request_id = current.manifest.request_id
        with store._transaction() as db:
            row, snapshot = store._row(db, request_id)
            if row["state"] != "observed" or snapshot.observation is None:
                raise ApprovalBrokerDenied("broker_not_observed")
            registration, observation = snapshot.registration, snapshot.observation
            store._revalidate(current, registration)
            now = store._now()
            run, native = registration.control_run, registration.native_policy
            if (
                not observation.observed_at <= now < observation.expires_at
                or approval.manifest_digest != current.manifest.digest
                or approval.control_repository_id != str(run.repository_id)
                or approval.control_workflow_digest != native.workflow_digest
                or approval.run_id != str(run.run_id) or approval.run_attempt != 1
                or approval.gate_environment != native.gate_environment
                or approval.approval_evidence_digest != observation.digest
                or not current.manifest.created_at <= approval.approved_at <= now
                or not now < approval.expires_at <= observation.expires_at
                or profile.digest != current.manifest.execution_profile_digest
            ):
                raise ApprovalBrokerDenied("broker_approval_mismatch")
            db.execute("UPDATE approval_runs SET state='preparing' WHERE request_id=?", (request_id,))
    except ApprovalBrokerDenied:
        raise
    except Exception:
        # Trusted storage validation may throw other ledger-domain errors; do
        # not expose their paths, inputs or arbitrary exception strings.
        raise ApprovalBrokerDenied("broker_invalid_inputs") from None

    try:
        _files(store, coordinator)
        store._revalidate(current, registration)
        if not observation.observed_at <= store._now() < min(observation.expires_at, approval.expires_at):
            raise ApprovalBrokerDenied("broker_not_valid")
        receipt = coordinator.enqueue(current, approval, profile)
        # Receipt is metadata, not adoption proof. Persist only the confirmed
        # return from this call, never inspect/recover a previous enqueue.
        if type(receipt) is not ExecutionReceipt:
            raise ApprovalBrokerDenied("broker_completion_unknown")
        _uuid(receipt.request_id)
        _uuid(receipt.execution_id)
        _timestamp(receipt.consumed_at, "consumed_at")
        if (
            receipt.request_id != request_id
            or receipt.manifest_digest != current.manifest.digest
            or not observation.observed_at <= receipt.consumed_at < min(
                observation.expires_at, approval.expires_at,
            )
        ):
            raise ApprovalBrokerDenied("broker_completion_unknown")
        payload = _canonical(asdict(receipt))
        with store._transaction() as db:
            row, _ = store._row(db, request_id)
            if row["state"] != "preparing":
                raise ApprovalBrokerDenied("broker_completion_unknown")
            db.execute(
                "UPDATE approval_runs SET state='prepared',receipt=?,receipt_digest=? WHERE request_id=?",
                (payload, sha256_digest(payload.encode("utf-8")), request_id),
            )
        return receipt
    except BaseException as error:
        try:
            store._terminal(request_id, "preparing", "unknown", "broker_completion_unknown")
        except Exception:
            raise ApprovalBrokerDenied("broker_completion_unknown") from None
        if not isinstance(error, Exception):
            raise
        raise ApprovalBrokerDenied("broker_completion_unknown") from None
