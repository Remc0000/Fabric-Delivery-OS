"""Real ephemeral signatures and disposable synthetic D: input objects only."""

from contextlib import ExitStack, closing
from dataclasses import replace
import json
from pathlib import Path
import socket
import sqlite3
import tempfile
import unittest
from unittest.mock import Mock, patch
from uuid import uuid4

from fabric_delivery_authority import verify_scope
from fabric_delivery_core.authorization import SQLiteAuthorizationStore
from fabric_delivery_core.registry_dispatch import SQLiteRegistryDispatchStore
from fabric_delivery_input_objects import PrivateInputObjectStore
from fabric_delivery_scope_input import StoredScopeInputDenied, read_stored_scope
import fabric_delivery_scope_input._reader as reader
from test_authority_verifier import HAS_CRYPTO, SyntheticFixture


@unittest.skipUnless(HAS_CRYPTO, "authority extra unavailable; no cryptographic proof")
class StoredScopeInputTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="fdo-scope-input-", dir="D:\\")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.fixture = SyntheticFixture()
        self.now = self.fixture.now - 40
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        self.guards = [
            self.stack.enter_context(patch.object(socket, "socket", side_effect=AssertionError("socket forbidden"))),
            self.stack.enter_context(patch.object(SQLiteAuthorizationStore, "authorize", side_effect=AssertionError("grant forbidden"))),
            self.stack.enter_context(patch.object(SQLiteAuthorizationStore, "freeze", side_effect=AssertionError("freeze forbidden"))),
            self.stack.enter_context(patch.object(SQLiteRegistryDispatchStore, "enqueue", side_effect=AssertionError("enqueue forbidden"))),
            self.stack.enter_context(patch("fabric_delivery_core.agent_runtime.run_agent_once", side_effect=AssertionError("model forbidden"))),
        ]
        self.store, self.reference = self.new_store(self.root, self.now, self.fixture.now + 150)

    def tearDown(self):
        for guard in self.guards:
            guard.assert_not_called()

    def new_store(self, directory, frozen_at, deadline):
        self.now = frozen_at
        store = PrivateInputObjectStore.create(directory, clock=lambda: self.now)
        f = self.fixture
        reference = store.freeze(
            f.request["manifest"]["request_id"], f.input_bytes,
            expected_digest=f.request["manifest"]["input_digest"], expires_at=deadline,
        )
        f.seal["storage_object_id"] = reference.storage_object_id
        self.now = f.now
        return store, reference

    def call(self, **changes):
        return read_stored_scope(
            changes.pop("store", self.store), changes.pop("reference", self.reference),
            changes.pop("bundle", self.fixture.scope_bundle()),
            changes.pop("context", self.fixture.context()),
            clock=changes.pop("clock", lambda: self.now), **changes,
        )

    def deny(self, call, reason=None):
        with self.assertRaises(StoredScopeInputDenied) as caught:
            call()
        self.assertRegex(str(caught.exception), r"^stored_scope_[a-z_]+$")
        if reason:
            self.assertEqual(str(caught.exception), reason)
        self.assertIsNone(caught.exception.__cause__)

    def test_signed_scope_matches_actual_bytes_reference_and_inert_receipt(self):
        result = self.call()
        self.assertEqual(result.input_bytes, self.fixture.input_bytes)
        self.assertEqual(result.reference_digest, self.reference.digest)
        self.assertEqual(result.input_snapshot_digest, self.store.snapshot_digest)
        self.assertFalse(result.execution_enabled)
        self.assertTrue(result.requires_reverification)
        receipt = json.loads(result.to_json())
        self.assertFalse(receipt["fresh_scope_consumption_or_grant"])
        self.assertNotIn("input_bytes", receipt)
        self.assertNotIn(self.fixture.input_bytes.decode(), result.to_json())

    def test_valid_signature_with_wrong_object_id_is_not_storage_proof(self):
        f = self.fixture
        f.seal["storage_object_id"] = str(uuid4())
        bundle = f.scope_bundle()
        self.assertEqual(verify_scope(bundle, f.context()).kind, "scope")
        self.deny(lambda: self.call(bundle=bundle), "stored_scope_binding_denied")

    def test_valid_signed_window_must_be_contained_in_actual_object(self):
        f = self.fixture
        for name, frozen_at, deadline in (
            ("late-freeze", f.now - 20, f.now + 150),
            ("short-object", f.now - 40, f.now + 100),
        ):
            directory = self.root / name
            directory.mkdir()
            store, reference = self.new_store(directory, frozen_at, deadline)
            bundle = f.scope_bundle()
            self.assertEqual(verify_scope(bundle, f.context()).kind, "scope")
            self.deny(lambda: self.call(store=store, reference=reference, bundle=bundle),
                      "stored_scope_binding_denied")

    def test_external_bundle_bytes_cannot_replace_stored_input(self):
        bundle = replace(self.fixture.scope_bundle(), input_bytes=b"other synthetic bytes")
        self.deny(lambda: self.call(bundle=bundle), "stored_scope_binding_denied")

    def test_bad_signature_and_constructed_evidence_are_not_signed_inputs(self):
        bundle = self.fixture.scope_bundle()
        prefix, body, signature = bundle.input_seal_jws.split(".")
        altered = ("A" if signature[0] != "A" else "B") + signature[1:]
        self.deny(lambda: self.call(bundle=replace(bundle, input_seal_jws=f"{prefix}.{body}.{altered}")),
                  "stored_scope_crypto_denied")
        self.deny(lambda: self.call(bundle=verify_scope(bundle, self.fixture.context())),
                  "stored_scope_invalid")
        self.deny(lambda: self.call(reference={"verified": True}), "stored_scope_invalid")
        self.deny(lambda: self.call(context={"authenticated": True}), "stored_scope_invalid")
        self.deny(lambda: self.call(bundle=replace(bundle, scope_evidence=b"{" * 262145)),
                  "stored_scope_invalid")

    def test_actual_clock_must_match_entry_and_bound_return(self):
        f = self.fixture
        self.deny(lambda: self.call(clock=lambda: f.now + 1), "stored_scope_clock_denied")
        self.deny(lambda: self.call(clock=lambda: True), "stored_scope_clock_denied")
        for values in ([f.now, f.now - 1], [f.now, f.now + 5], [f.now, f.now + 31]):
            self.deny(lambda: self.call(clock=Mock(side_effect=values)), "stored_scope_expired")
        self.deny(lambda: self.call(clock=Mock(side_effect=OSError("synthetic private clock failure"))),
                  "stored_scope_clock_denied")

    def test_storage_is_rechecked_after_signature_verification(self):
        original = reader.verify_scope
        def changed(bundle, context):
            proof = original(bundle, context)
            with closing(sqlite3.connect(self.root / "input-objects.sqlite")) as db, db:
                db.execute("UPDATE objects SET input=?", (b"synthetic changed bytes",))
            return proof
        with patch.object(reader, "verify_scope", changed):
            self.deny(lambda: self.call(), "stored_scope_input_denied")

    def test_successful_catalog_change_during_verification_is_drift(self):
        original = reader.verify_scope
        def changed(bundle, context):
            proof = original(bundle, context)
            self.store.freeze(
                str(uuid4()), self.fixture.input_bytes,
                expected_digest=self.reference.input_digest, expires_at=self.now + 60,
            )
            return proof
        with patch.object(reader, "verify_scope", changed):
            self.deny(lambda: self.call(), "stored_scope_drift_denied")

    def test_declarations_are_cloned_before_trusted_clock_callback(self):
        bundle = self.fixture.scope_bundle()
        context = self.fixture.context()
        reference = replace(self.reference)
        def changed():
            object.__setattr__(bundle, "input_bytes", b"changed caller declaration")
            object.__setattr__(context, "now", self.fixture.now + 1000)
            object.__setattr__(reference, "input_byte_count", True)
            return self.now
        result = self.call(bundle=bundle, context=context, reference=reference, clock=changed)
        self.assertEqual(result.input_bytes, self.fixture.input_bytes)
        self.assertEqual(result.reference_digest, self.reference.digest)

    def test_quarantined_input_store_does_not_attempt_scope_verification(self):
        guard = self.root / "input-objects.sqlite.guard"
        guard.write_bytes(guard.read_bytes().replace(b":0\n", b":1\n"))
        with patch.object(reader, "verify_scope", side_effect=AssertionError("must not verify")) as operation:
            self.deny(lambda: self.call(), "stored_scope_input_denied")
            operation.assert_not_called()


if __name__ == "__main__":
    unittest.main()
