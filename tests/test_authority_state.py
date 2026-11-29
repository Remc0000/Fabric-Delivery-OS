"""Only disposable D: state and ephemeral synthetic signatures, never real people."""

from contextlib import ExitStack, closing
from dataclasses import replace
import hashlib
import json
import multiprocessing
import os
from pathlib import Path
import sqlite3
import socket
import tempfile
import unittest
from unittest.mock import patch
from uuid import uuid4

from fabric_delivery_authority import AuthorityKeyPin
from fabric_delivery_authority._records import _canonical_bytes, _hash
from fabric_delivery_authority._verifier import _libraries
from fabric_delivery_authority_state import AuthorityStateDenied, AuthorityStateStore
import fabric_delivery_authority_state._state as state_code
from fabric_delivery_core.authorization import SQLiteAuthorizationStore
from fabric_delivery_core.registry_dispatch import SQLiteRegistryDispatchStore
from test_authority_verifier import SyntheticFixture


def _guards(stack):
    # Prime SSL's class imports, not a network, before replacing socket.socket.
    _libraries()
    return [
        stack.enter_context(patch.object(socket, "socket", side_effect=AssertionError("socket forbidden"))),
        stack.enter_context(patch.object(SQLiteAuthorizationStore, "authorize", side_effect=AssertionError("grant forbidden"))),
        stack.enter_context(patch.object(SQLiteAuthorizationStore, "freeze", side_effect=AssertionError("freeze forbidden"))),
        stack.enter_context(patch.object(SQLiteRegistryDispatchStore, "enqueue", side_effect=AssertionError("enqueue forbidden"))),
        stack.enter_context(patch("fabric_delivery_core.agent_runtime.run_agent_once", side_effect=AssertionError("model forbidden"))),
    ]


def _worker(path, store_id, identities, challenge_id, bundle, context, ready, start, output, crash=False):
    with ExitStack() as stack:
        guards = _guards(stack)
        stack.enter_context(patch.object(state_code, "_now", return_value=context.now))
        store = AuthorityStateStore.open(Path(path), store_id, identities)
        ready.put("ready")
        if not start.wait(30):
            os._exit(74)
        if crash:
            class CrashConnection(sqlite3.Connection):
                def commit(self):
                    super().commit()
                    os._exit(73)
            stack.enter_context(patch.object(
                state_code, "_connect",
                side_effect=lambda p: sqlite3.connect(p.as_uri() + "?mode=rw", uri=True, isolation_level=None, factory=CrashConnection),
            ))
        try:
            result = store.consume_execution(challenge_id, bundle, context)
            output.put(result.state)
        except AuthorityStateDenied as exc:
            output.put(exc.reason)
        for guard in guards:
            guard.assert_not_called()


class AuthorityStateTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        self.guards = _guards(self.stack)
        self.clock = self.stack.enter_context(patch.object(state_code, "_now", return_value=2000000000))

    def tearDown(self):
        for guard in self.guards:
            guard.assert_not_called()

    def prepared(self, decision="approve"):
        f = SyntheticFixture()
        f.consent = {**f.consent, "decision": decision}
        f.authority = {**f.authority, "consent": f.consent, "consent_digest": _hash(f.consent)}
        self.clock.return_value = f.now
        store = AuthorityStateStore.create(self.root / (str(uuid4()) + ".db"))
        prepared = store.prepare_execution(f.scope_bundle(), _canonical_bytes(f.consent), f.context(), f.now + 45)
        # Check persisted record BEFORE signing its exact challenge.
        with closing(sqlite3.connect(store.path)) as db, db:
            persisted = db.execute("SELECT record FROM challenges").fetchone()[0]
        self.assertEqual(hashlib.sha256(persisted).digest(), hashlib.sha256(prepared.challenge).digest())
        self.assertNotEqual(hashlib.sha256(prepared.challenge).digest(), hashlib.sha256(f.context().execution_challenge).digest())
        challenge = json.loads(prepared.challenge)
        f.execution_challenge = challenge
        f.authority = {
            **f.authority, "assertion": f.assertion(challenge, 2),
            "challenge_record_digest": _hash(challenge), "confirmation_committed_at": f.now + 1,
        }
        ctx = replace(f.context(), now=f.now + 2, snapshot_created_at=f.now + 2, snapshot_expires_at=f.now + 5)
        self.clock.return_value = ctx.now
        return f, store, prepared, ctx

    def deny(self, call, reason=None):
        with self.assertRaises(AuthorityStateDenied) as caught:
            call()
        if reason:
            self.assertEqual(caught.exception.reason, reason)
        self.assertEqual(str(caught.exception), caught.exception.reason)
        return caught.exception.reason

    def counts(self, store):
        with closing(sqlite3.connect(store.path)) as db, db:
            return (
                db.execute("SELECT count(*) FROM consumptions").fetchone()[0],
                db.execute("SELECT sign_count FROM counters").fetchone()[0],
                db.execute("SELECT count(*) FROM terminal_ids").fetchone()[0],
            )

    def test_persisted_fresh_exact_signature_consumes_approval_and_rejection(self):
        for decision in ("approve", "reject"):
            with self.subTest(decision=decision):
                f, store, issued, ctx = self.prepared(decision)
                receipt = store.consume_execution(issued.challenge_id, f.bundle(), ctx)
                self.assertEqual((receipt.state, receipt.decision), ("consumed", decision))
                self.assertFalse(receipt.execution_enabled)
                self.assertTrue(receipt.requires_external_reverification)
                self.assertEqual(self.counts(store), (1, 2, 7))
                reopened = AuthorityStateStore.open(store.path, store.store_id, store.file_identities)
                self.assertEqual(reopened.inspect(issued.challenge_id).state, "consumed")
                self.deny(lambda: reopened.consume_execution(issued.challenge_id, f.bundle(), ctx), "state_replayed")

    def test_wrong_binding_epoch_pins_credential_counter_and_expiry_burn_without_advancing(self):
        for mutation in ("challenge", "epoch", "pins", "credential", "counter", "expiry", "signature"):
            with self.subTest(mutation=mutation):
                f, store, issued, ctx = self.prepared()
                bundle = f.bundle()
                if mutation == "challenge":
                    ctx = replace(ctx, execution_challenge=_canonical_bytes({**f.execution_challenge, "session_digest": "sha256:" + "a" * 64}))
                elif mutation == "epoch":
                    ctx = replace(ctx, enrollment_epoch=2)
                elif mutation == "pins":
                    old = ctx.keys[0]
                    ctx = replace(ctx, keys=(AuthorityKeyPin(old.purpose, old.key_version, "wrong-issuer", old.audience, old.spki),) + ctx.keys[1:])
                elif mutation == "credential":
                    bad = {**f.authority, "assertion": {**f.authority["assertion"], "credential_id": "d3Jvbmc"}}
                    bundle = replace(bundle, authority_jws=f.signed("authority", bad))
                elif mutation == "counter":
                    ctx = replace(ctx, current_sign_count=2)
                elif mutation == "expiry":
                    ctx = replace(ctx, now=f.now + 45, snapshot_created_at=f.now + 45, snapshot_expires_at=f.now + 50)
                    self.clock.return_value = ctx.now
                else:
                    bad = {**f.authority, "assertion": f.assertion(f.execution_challenge, 2, flags=1)}
                    bundle = replace(bundle, authority_jws=f.signed("authority", bad))
                self.deny(lambda: store.consume_execution(issued.challenge_id, bundle, ctx))
                self.assertEqual(store.inspect(issued.challenge_id).state, "denied")
                self.assertEqual(self.counts(store), (0, 1, 0))
                self.deny(lambda: store.consume_execution(issued.challenge_id, f.bundle(), ctx), "state_replayed")

    def test_same_binding_never_reissued_before_or_after_consumption(self):
        f, store, issued, ctx = self.prepared()
        self.clock.return_value = f.now
        self.deny(lambda: store.prepare_execution(f.scope_bundle(), _canonical_bytes(f.consent), f.context(), f.now + 45), "state_replayed")
        self.clock.return_value = ctx.now
        store.consume_execution(issued.challenge_id, f.bundle(), ctx)
        changed = {**f.consent, "decision_id": str(uuid4())}
        current = replace(ctx, current_sign_count=2)
        self.deny(lambda: store.prepare_execution(f.scope_bundle(), _canonical_bytes(changed), current, f.now + 45), "state_replayed")
        self.assertEqual(self.counts(store), (1, 2, 7))

    def test_two_processes_cannot_consume_same_challenge_or_counter_twice(self):
        f, store, issued, ctx = self.prepared()
        mp = multiprocessing.get_context("spawn")
        ready, output, start = mp.Queue(), mp.Queue(), mp.Event()
        args = (str(store.path), store.store_id, store.file_identities, issued.challenge_id, f.bundle(), ctx, ready, start, output)
        children = [mp.Process(target=_worker, args=args) for _ in range(2)]
        try:
            for child in children:
                child.start()
            for _ in children:
                self.assertEqual(ready.get(timeout=30), "ready")
            start.set()
            results = [output.get(timeout=45) for _ in children]
            for child in children:
                child.join(30)
                self.assertEqual(child.exitcode, 0)
            self.assertEqual(results.count("consumed"), 1)
            self.assertTrue(all(r in ("consumed", "state_replayed", "state_quarantined") for r in results))
            self.assertEqual(self.counts(store), (1, 2, 7))
        finally:
            for child in children:
                if child.is_alive():
                    child.terminate()
                    child.join()
            ready.close()
            output.close()

    def test_rollback_and_commit_faults_quarantine_pending_or_consumed_without_refund(self):
        for fault in ("write", "rollback", "commit_before", "commit_after"):
            with self.subTest(fault=fault):
                f, store, issued, ctx = self.prepared()
                class FaultConnection(sqlite3.Connection):
                    def execute(self, sql, *args):
                        if fault in ("write", "rollback") and sql.startswith("INSERT INTO consumptions"):
                            raise sqlite3.OperationalError("synthetic storage fault")
                        return super().execute(sql, *args)

                    def commit(self):
                        if fault == "commit_before":
                            raise sqlite3.OperationalError("synthetic precommit fault")
                        super().commit()
                        if fault == "commit_after":
                            raise sqlite3.OperationalError("synthetic postcommit fault")

                    def rollback(self):
                        super().rollback()
                        if fault == "rollback":
                            raise sqlite3.OperationalError("synthetic rollback fault")

                with patch.object(state_code, "_connect", side_effect=lambda p: sqlite3.connect(
                    p.as_uri() + "?mode=rw", uri=True, isolation_level=None, factory=FaultConnection,
                )):
                    self.deny(lambda: store.consume_execution(issued.challenge_id, f.bundle(), ctx), "state_outcome_unknown")
                self.deny(lambda: AuthorityStateStore.open(store.path, store.store_id, store.file_identities), "state_quarantined")
                self.assertEqual(self.counts(store), (1, 2, 7) if fault == "commit_after" else (0, 1, 0))

    def test_crash_after_commit_before_receipt_leaves_consumption_burned_and_guard_armed(self):
        f, store, issued, ctx = self.prepared()
        mp = multiprocessing.get_context("spawn")
        ready, output, start = mp.Queue(), mp.Queue(), mp.Event()
        child = mp.Process(target=_worker, args=(
            str(store.path), store.store_id, store.file_identities, issued.challenge_id,
            f.bundle(), ctx, ready, start, output, True,
        ))
        try:
            child.start()
            self.assertEqual(ready.get(timeout=30), "ready")
            start.set()
            child.join(45)
            self.assertEqual(child.exitcode, 73)
            self.assertEqual(self.counts(store), (1, 2, 7))
            self.deny(lambda: AuthorityStateStore.open(store.path, store.store_id, store.file_identities), "state_quarantined")
        finally:
            if child.is_alive():
                child.terminate()
                child.join()
            ready.close()
            output.close()

    def test_wrong_database_schema_journal_paths_and_file_replacement_are_not_adopted(self):
        self.deny(lambda: AuthorityStateStore.create(Path(":memory:")), "state_path_denied")
        self.deny(lambda: AuthorityStateStore.create(Path("relative.db")), "state_path_denied")
        for drift in ("schema", "store", "journal", "replacement"):
            with self.subTest(drift=drift):
                f, store, issued, ctx = self.prepared()
                if drift == "schema":
                    with closing(sqlite3.connect(store.path)) as db, db:
                        db.execute("CREATE TABLE extra (value TEXT)")
                    self.deny(lambda: AuthorityStateStore.open(store.path, store.store_id, store.file_identities), "state_schema_denied")
                elif drift == "store":
                    self.deny(lambda: AuthorityStateStore.open(store.path, str(uuid4()), store.file_identities), "state_quarantined")
                elif drift == "journal":
                    with closing(sqlite3.connect(store.path)) as db, db:
                        db.execute("PRAGMA journal_mode=WAL")
                    self.deny(lambda: store.inspect(issued.challenge_id), "state_schema_denied")
                else:
                    replacement = store.guard.with_name(store.guard.name + ".replacement")
                    replacement.write_bytes(store.guard.read_bytes())
                    os.replace(replacement, store.guard)
                    self.deny(lambda: AuthorityStateStore.open(store.path, store.store_id, store.file_identities), "state_file_replaced")
                self.deny(lambda: AuthorityStateStore.create(store.path), "state_path_denied")

    def test_sqlite_lookalike_trigger_denies_before_consumption_counter_or_state_effect(self):
        f, store, issued, ctx = self.prepared()
        guard_before = hashlib.sha256(store.guard.read_bytes()).digest()
        with closing(sqlite3.connect(store.path)) as db, db:
            db.execute("""CREATE TRIGGER sqliteXtrig AFTER UPDATE OF sign_count ON counters
                BEGIN UPDATE meta SET last_time=last_time+100; END""")
            before = db.execute("SELECT state,reason FROM challenges").fetchone()
            clock_before = db.execute("SELECT last_time FROM meta").fetchone()[0]
        self.deny(
            lambda: store.consume_execution(issued.challenge_id, f.bundle(), ctx),
            "state_schema_denied",
        )
        self.assertEqual(self.counts(store), (0, 1, 0))
        self.assertEqual(hashlib.sha256(store.guard.read_bytes()).digest(), guard_before)
        with closing(sqlite3.connect(store.path)) as db, db:
            self.assertEqual(db.execute("SELECT state,reason FROM challenges").fetchone(), before)
            self.assertEqual(db.execute("SELECT last_time FROM meta").fetchone()[0], clock_before)

    def test_no_arbitrary_counter_bootstrap_scope_join_or_stale_clock_context(self):
        f = SyntheticFixture()
        store = AuthorityStateStore.create(self.root / "bootstrap.db")
        self.deny(lambda: store.prepare_execution(
            f.scope_bundle(), _canonical_bytes(f.consent),
            replace(f.context(), current_sign_count=9), f.now + 45,
        ), "state_counter_denied")
        self.deny(lambda: store.consume_scope(), "state_scope_join_unsupported")
        f, store, issued, ctx = self.prepared()
        self.clock.return_value = ctx.now + 1
        self.deny(lambda: store.consume_execution(issued.challenge_id, f.bundle(), ctx), "state_expired")
        self.assertEqual(self.counts(store), (0, 1, 0))
        self.assertEqual(store.inspect(issued.challenge_id).state, "denied")
        # A fully signed historical scope under relabeled enrollment must not
        # create a fresh counter namespace for the same RP/credential/public key.
        f, store, issued, ctx = self.prepared()
        store.consume_execution(issued.challenge_id, f.bundle(), ctx)
        f.enrollment = {**f.enrollment, "user_handle": "YWxpYXM"}
        enrolled = _hash(f.enrollment)
        f.scope = {**f.scope, "enrollment_digest": enrolled}
        f.scope_challenge = f.challenge(f.scope, "FDO/scope/v1", f.now - 40, f.now - 20)
        f.scope_evidence = {
            **f.scope_evidence, "scope_payload": f.scope, "enrollment_digest": enrolled,
            "challenge_record_digest": _hash(f.scope_challenge),
            "assertion": f.assertion(f.scope_challenge, 1),
        }
        scoped = _hash(f.scope_evidence)
        f.seal = {
            **f.seal, "scope_payload_digest": _hash(f.scope),
            "scope_evidence_digest": scoped, "enrollment_digest": enrolled,
        }
        f.run = {**f.run, "scope_evidence_digest": scoped}
        f.consent = {
            **f.consent, "decision_id": str(uuid4()), "enrollment_digest": enrolled,
            "scope_evidence_digest": scoped, "input_seal_digest": _hash(f.seal),
            "run_link": f.run, "run_link_digest": _hash(f.run),
        }
        relabeled = replace(f.context(), now=ctx.now, snapshot_created_at=ctx.now, snapshot_expires_at=ctx.now + 5)
        self.clock.return_value = ctx.now
        self.deny(lambda: store.prepare_execution(
            f.scope_bundle(), _canonical_bytes(f.consent), relabeled, f.now + 45,
        ), "state_counter_denied")
        self.assertEqual(self.counts(store), (1, 2, 7))
