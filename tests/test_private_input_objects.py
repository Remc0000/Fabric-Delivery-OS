"""Disposable synthetic D: bytes only; no authenticated upload or live state."""

from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack, closing
from dataclasses import asdict, replace
import hashlib
import json
from pathlib import Path
import socket
import sqlite3
import tempfile
import threading
import unittest
from unittest.mock import Mock, patch
from uuid import uuid4

from fabric_delivery_authority import parse_record
from fabric_delivery_authority_state import _state as state_code
from fabric_delivery_core.authorization import SQLiteAuthorizationStore
from fabric_delivery_core.registry_dispatch import SQLiteRegistryDispatchStore
from fabric_delivery_input_objects import FrozenInputReference, InputObjectDenied, PrivateInputObjectStore
from fabric_delivery_input_objects._objects import _InputState
from test_authority_verifier import SyntheticFixture


class PrivateInputObjectTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="fdo-input-object-", dir="D:\\")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        self.guards = [
            self.stack.enter_context(patch.object(socket, "socket", side_effect=AssertionError("socket forbidden"))),
            self.stack.enter_context(patch.object(SQLiteAuthorizationStore, "authorize", side_effect=AssertionError("grant forbidden"))),
            self.stack.enter_context(patch.object(SQLiteAuthorizationStore, "freeze", side_effect=AssertionError("freeze forbidden"))),
            self.stack.enter_context(patch.object(SQLiteRegistryDispatchStore, "enqueue", side_effect=AssertionError("enqueue forbidden"))),
            self.stack.enter_context(patch("fabric_delivery_core.agent_runtime.run_agent_once", side_effect=AssertionError("model forbidden"))),
        ]
        self.now = 2000000000
        self.raw = b"Synthetic private bytes\r\n"
        self.request = str(uuid4())
        self.store = PrivateInputObjectStore.create(self.root, clock=lambda: self.now)

    def tearDown(self):
        for guard in self.guards:
            guard.assert_not_called()

    def freeze(self, raw=None, request=None, **changes):
        raw = self.raw if raw is None else raw
        return self.store.freeze(
            self.request if request is None else request, raw,
            **{"expected_digest": "sha256:" + hashlib.sha256(raw).hexdigest(),
               "expires_at": self.now + 60, **changes},
        )

    def reopen(self, **changes):
        return PrivateInputObjectStore(
            self.root, changes.get("store_id", self.store.store_id),
            changes.get("identities", self.store.file_identities),
            changes.get("snapshot", self.store.snapshot_digest), clock=lambda: self.now,
        )

    def deny(self, call, reason=None):
        with self.assertRaises(InputObjectDenied) as caught:
            call()
        if reason:
            self.assertEqual(str(caught.exception), reason)
        self.assertRegex(str(caught.exception), r"^input_object_[a-z_]+$")
        self.assertIsNone(caught.exception.__cause__)

    def edit(self, sql, parameters=()):
        with closing(sqlite3.connect(self.root / "input-objects.sqlite")) as db, db:
            db.execute(sql, parameters)

    def test_exact_utf8_reference_and_independent_reopen(self):
        raw = "Synthetic caf\u00e9\r\n\u0000".encode("utf-8")
        reference = self.freeze(raw)
        self.assertEqual(self.store.read(reference), raw)
        self.assertEqual(self.reopen().inspect(self.request), reference)
        self.assertEqual(self.reopen().read(reference), raw)
        receipt = json.loads(reference.to_json())
        self.assertFalse(receipt["execution_enabled"])
        self.assertNotIn("caf", reference.to_json())
        self.assertNotIn("input", receipt)
        self.assertFalse(hasattr(self.store, "prepare_execution"))
        self.assertFalse(hasattr(self.store, "consume_execution"))

    def test_existing_input_seal_grammar_binding_is_not_authentication(self):
        fixture = SyntheticFixture()
        reference = self.freeze(fixture.input_bytes, fixture.request["manifest"]["request_id"])
        seal = {**fixture.seal, "storage_object_id": reference.storage_object_id}
        parsed = parse_record("input_seal", state_code._canonical(seal))
        self.assertEqual(parsed.canonical_bytes, state_code._canonical(seal))
        self.assertEqual(seal["input_digest"], reference.input_digest)
        self.assertEqual(seal["input_byte_count"], reference.input_byte_count)
        self.assertFalse(reference.execution_enabled)

    def test_invalid_bytes_hash_uuid_and_scalar_types_leave_no_row(self):
        for raw in (b"", b"\xef\xbb\xbfcontent", b"\xff", b"x" * 65537):
            with self.subTest(raw_length=len(raw)):
                self.deny(lambda: self.freeze(raw), "input_object_bytes_denied")
        self.deny(lambda: self.freeze(expected_digest="sha256:" + "0" * 64), "input_object_binding_changed")
        for request in (str(uuid4()).upper(), "../../private", str(uuid4()).replace("-", ""), True):
            self.deny(lambda: self.freeze(request=request), "input_object_reference_denied")
        for expiry in (True, 2.5, "later"):
            self.deny(lambda: self.freeze(expires_at=expiry), "input_object_reference_denied")
        self.freeze()

    def test_exact_size_limit_and_permanent_request_uniqueness(self):
        reference = self.freeze(b"x" * 65536)
        self.assertEqual(len(self.store.read(reference)), 65536)
        self.deny(lambda: self.freeze(b"x" * 65536), "input_object_attempt_burned")
        self.deny(lambda: self.reopen().freeze(
            self.request, b"other", expected_digest="sha256:" + hashlib.sha256(b"other").hexdigest(),
            expires_at=self.now + 60,
        ), "input_object_attempt_burned")
        self.now += 61
        self.deny(lambda: self.store.read(reference), "input_object_expired")
        self.deny(lambda: self.freeze(), "input_object_attempt_burned")

    def test_expiry_clock_rollback_and_invalid_clock(self):
        self.deny(lambda: self.freeze(expires_at=self.now), "input_object_expired")
        self.deny(lambda: self.freeze(expires_at=self.now + 3601), "input_object_expired")
        reference = self.freeze()
        self.now -= 1
        self.deny(lambda: self.reopen().read(reference), "input_object_expired")
        self.now += 3
        self.store.read(reference)
        self.now -= 1
        self.deny(lambda: self.store.read(reference), "input_object_expired")
        self.store._clock = lambda: True
        self.deny(lambda: self.store.inspect(self.request), "input_object_expired")

    def test_reference_rebinding_and_forged_dto_are_denied(self):
        reference = self.freeze()
        self.deny(lambda: self.store.read(asdict(reference)), "input_object_reference_denied")
        self.deny(lambda: self.store.read(replace(reference, storage_object_id=str(uuid4()))))
        forged = replace(reference)
        object.__setattr__(forged, "input_byte_count", True)
        self.deny(lambda: self.store.read(forged), "input_object_reference_denied")
        self.deny(lambda: self.store.read(replace(reference, expires_at=reference.expires_at + 1)))

    def test_late_return_is_denied_without_undoing_committed_input(self):
        self.store._clock = Mock(side_effect=[self.now, self.now, self.now + 60])
        self.deny(lambda: self.freeze(), "input_object_expired")
        self.now += 61
        self.deny(lambda: self.reopen(), "input_object_binding_changed")
        second = self.root / "second"
        second.mkdir()
        reopened = PrivateInputObjectStore.create(second, clock=lambda: self.now)
        next_request = str(uuid4())
        reference = reopened.freeze(
            next_request, self.raw, expected_digest="sha256:" + hashlib.sha256(self.raw).hexdigest(),
            expires_at=self.now + 60,
        )
        reopened._clock = Mock(side_effect=[self.now, self.now, self.now + 60])
        self.deny(lambda: reopened.read(reference), "input_object_expired")

    def test_mutated_bytes_and_bounded_sql_reads(self):
        reference = self.freeze()
        self.edit("UPDATE objects SET input=?", (b"tampered private bytes",))
        self.deny(lambda: self.store.read(reference))
        with closing(sqlite3.connect(self.root / "input-objects.sqlite")) as db, db:
            db.execute("PRAGMA ignore_check_constraints=ON")
            db.execute("UPDATE objects SET input=?,record=?", (b"x" * 100000, b"y" * 10000))
        self.deny(lambda: self.store.inspect(self.request))

    def test_noncanonical_duplicate_extra_and_malformed_records(self):
        reference = self.freeze()
        record = asdict(reference)
        canonical = state_code._canonical(record)
        variants = (
            json.dumps(record, indent=2).encode(), b'{"request_id":"one","request_id":"two"}',
            state_code._canonical({**record, "extra": "private"}), b'{"partial":',
            b"\xff", state_code._canonical({**record, "input_byte_count": True}),
        )
        for raw in variants:
            self.edit("UPDATE objects SET record=?", (raw,))
            self.deny(lambda: self.store.read(reference))
        self.edit("UPDATE objects SET record=?", (canonical,))
        self.assertEqual(self.store.read(reference), self.raw)

    def test_store_and_file_identities_schema_and_aliases(self):
        reference = self.freeze()
        self.deny(lambda: self.reopen(store_id=str(uuid4())))
        self.deny(lambda: self.reopen(identities=((0, 0), (0, 0))))
        self.deny(lambda: self.reopen(snapshot="sha256:" + "0" * 64), "input_object_binding_changed")
        self.deny(lambda: PrivateInputObjectStore.create(self.root))
        for directory in (str(self.root) + "\\..", str(self.root) + ".", str(self.root) + ":ads", "relative"):
            self.deny(lambda: PrivateInputObjectStore.create(directory), "input_object_path_denied")
        self.edit("CREATE TABLE foreign_state (private TEXT)")
        self.deny(lambda: self.store.read(reference))
        self.deny(lambda: self.reopen())

    def test_guard_tampering_and_database_replacement_fail_closed(self):
        reference = self.freeze()
        guard = self.root / "input-objects.sqlite.guard"
        original = guard.read_bytes()
        guard.write_bytes(original.replace(b":0\n", b":1\n"))
        self.deny(lambda: self.store.read(reference), "input_object_quarantined")
        self.deny(lambda: self.reopen(), "input_object_quarantined")
        guard.write_bytes(original)
        database = self.root / "input-objects.sqlite"
        database.rename(self.root / "retained-original.sqlite")
        database.write_bytes(b"not the original database")
        self.deny(lambda: self.store.read(reference))

    def test_commit_failure_preserves_dirty_guard_and_refuses_reopen(self):
        class FailedCommit(sqlite3.Connection):
            def commit(self):
                super().commit()
                raise sqlite3.OperationalError("synthetic private failure")
        with patch.object(state_code, "_connect", side_effect=lambda path: sqlite3.connect(
            path.as_uri() + "?mode=rw", uri=True, isolation_level=None, factory=FailedCommit,
        )):
            self.deny(lambda: self.freeze(), "input_object_storage_uncertain")
        self.assertTrue((self.root / "input-objects.sqlite.guard").read_bytes().endswith(b":1\n"))
        self.deny(lambda: self.store.inspect(self.request), "input_object_quarantined")
        self.deny(lambda: self.reopen(), "input_object_quarantined")
        self.deny(lambda: PrivateInputObjectStore.create(self.root))

    def test_guard_arm_failure_preserves_burn_and_no_success_reference(self):
        with patch.object(state_code.os, "fsync", side_effect=OSError("synthetic private fsync failure")):
            self.deny(lambda: self.freeze(), "input_object_storage_uncertain")
        self.deny(lambda: self.store.inspect(self.request), "input_object_quarantined")
        self.deny(lambda: self.reopen(), "input_object_quarantined")

    def test_clear_failure_cannot_adopt_committed_rows_with_prior_snapshot(self):
        original = _InputState._guard_write
        before = self.store.snapshot_digest
        def failed_clear(store, armed):
            original(store, armed)
            if not armed:
                raise OSError("synthetic private failure after successful clear")
        with patch.object(_InputState, "_guard_write", failed_clear):
            self.deny(lambda: self.freeze(), "input_object_storage_uncertain")
        self.assertTrue((self.root / "input-objects.sqlite.guard").read_bytes().endswith(b":0\n"))
        self.assertEqual(self.store.snapshot_digest, before)
        self.deny(lambda: self.store.inspect(self.request), "input_object_quarantined")
        self.deny(lambda: self.reopen(), "input_object_binding_changed")

    def test_two_independent_connections_have_exactly_one_winner(self):
        stores = [self.reopen(), self.reopen()]
        barrier = threading.Barrier(2)
        original = _InputState._guard_read
        local = threading.local()
        def gated(store, **kwargs):
            original(store, **kwargs)
            if not getattr(local, "entered", False):
                local.entered = True
                barrier.wait(timeout=10)
        def run(store):
            try:
                return store.freeze(
                    self.request, self.raw, expected_digest="sha256:" + hashlib.sha256(self.raw).hexdigest(),
                    expires_at=self.now + 60,
                )
            except InputObjectDenied as error:
                return str(error)
        with patch.object(_InputState, "_guard_read", gated), ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(run, stores))
        winners = [value for value in results if type(value) is FrozenInputReference]
        self.assertEqual(len(winners), 1)
        self.assertIn("input_object_attempt_burned", results)
        completed = stores[results.index(winners[0])]
        self.assertEqual(self.reopen(snapshot=completed.snapshot_digest).read(winners[0]), self.raw)


if __name__ == "__main__":
    unittest.main()
