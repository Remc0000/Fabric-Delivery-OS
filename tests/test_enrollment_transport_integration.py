"""Synthetic Node serializer -> real ES256 verifier regression, not live enrollment."""

from __future__ import annotations

import base64
import hashlib
import json
import os
from pathlib import Path
import re
import socket
import subprocess
import unittest
from unittest.mock import patch

from fabric_delivery_enrollment import EnrollmentDenied, creation_challenge
from fabric_delivery_enrollment._ceremony import _b64
from test_enrollment_verifier import Fixture, _dump


ROOT = Path(__file__).resolve().parents[1]
PROOF = ROOT / ".build" / "transport-crypto-proof"
GREASE = {
    "other_keys_can_be_added_here":
        "do not compare clientDataJSON against a template. See https://goo.gl/yabPex"
}

NODE_SERIALIZE = r"""
import { pathToFileURL } from 'node:url';
import fs from 'node:fs';
import net from 'node:net';
import http from 'node:http';
import https from 'node:https';
import tls from 'node:tls';
import dgram from 'node:dgram';
import dns from 'node:dns';
const forbidden = () => { throw new Error('external effect forbidden'); };
Object.defineProperty(globalThis, 'navigator', { get: forbidden });
globalThis.fetch = forbidden;
globalThis.WebSocket = forbidden;
for (const [module, names] of [
  [net, ['connect', 'createConnection', 'createServer']],
  [http, ['request', 'get', 'createServer']],
  [https, ['request', 'get', 'createServer']],
  [tls, ['connect', 'createServer']],
  [dgram, ['createSocket']],
  [dns, ['lookup', 'resolve']],
]) for (const name of names) module[name] = forbidden;
const { serializeCreation, serializeConfirmation } =
  await import(pathToFileURL(process.argv[1]).href);
const input = JSON.parse(fs.readFileSync(0, 'utf8'));
const response = Object.fromEntries(Object.entries(input.response).map(
  ([name, value]) => [name, Uint8Array.from(Buffer.from(value, 'base64url')).buffer]
));
response.getTransports = forbidden;
response.getPublicKey = forbidden;
const credential = {
  id: input.id,
  rawId: Uint8Array.from(Buffer.from(input.rawId, 'base64url')).buffer,
  type: input.type,
  response,
  authenticatorAttachment: 'cross-platform',
  getClientExtensionResults: () => ({}),
};
const serialize = process.argv[2] === 'creation'
  ? serializeCreation : serializeConfirmation;
process.stdout.write(serialize(credential));
"""


def node_environment() -> dict[str, str]:
    """Allowlisted process environment: no inherited credentials or Node hooks."""
    if ROOT.drive.upper() != "D:":
        raise RuntimeError("Enrollment transport proof requires a D: worktree")
    (PROOF / "tmp").mkdir(parents=True, exist_ok=True)
    return {
        **{key: os.environ[key] for key in ("SystemRoot", "WINDIR") if key in os.environ},
        "TEMP": str(PROOF / "tmp"), "TMP": str(PROOF / "tmp"),
        "HOME": str(PROOF), "USERPROFILE": str(PROOF),
    }


class EnrollmentTransportIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        configured = os.environ.get("ENROLLMENT_NODE_EXE")
        if not configured or not Path(configured).is_absolute() or not Path(configured).is_file():
            raise RuntimeError("Set ENROLLMENT_NODE_EXE to an installed absolute Node executable; no skips")
        cls.node = configured
        version = subprocess.run(
            [cls.node, "--version"], cwd=ROOT, env=node_environment(),
            capture_output=True, text=True, check=True, timeout=15,
        ).stdout.strip()
        match = re.fullmatch(r"v(\d+)\.\d+\.\d+", version)
        if not match or int(match.group(1)) < 18:
            raise RuntimeError(f"Unsupported Node version: {version}; require Node >=18")

    def setUp(self):
        from fabric_delivery_core.authorization import SQLiteAuthorizationStore
        from fabric_delivery_core.registry_dispatch import SQLiteRegistryDispatchStore

        self.guards = [
            self.enterContext(patch.object(socket, "socket", side_effect=AssertionError("network"))),
            self.enterContext(patch("urllib.request.urlopen", side_effect=AssertionError("network"))),
            self.enterContext(patch.object(SQLiteAuthorizationStore, "authorize", side_effect=AssertionError("grant"))),
            self.enterContext(patch.object(SQLiteAuthorizationStore, "freeze", side_effect=AssertionError("freeze"))),
            self.enterContext(patch.object(SQLiteRegistryDispatchStore, "enqueue", side_effect=AssertionError("dispatch"))),
            self.enterContext(patch("fabric_delivery_core.agent_runtime.run_agent_once", side_effect=AssertionError("model"))),
        ]
        self.f = Fixture()

    def tearDown(self):
        for guard in self.guards:
            guard.assert_not_called()

    def serialize(self, kind: str, synthetic: bytes) -> bytes:
        result = subprocess.run(
            [self.node, "--input-type=module", "-e", NODE_SERIALIZE,
             str(ROOT / "examples" / "enrollment-client.mjs"), kind],
            input=synthetic, cwd=ROOT, env=node_environment(),
            capture_output=True, check=True, timeout=15,
        )
        self.assertEqual(result.stderr, b"")
        before, after = json.loads(synthetic), json.loads(result.stdout)
        self.assertEqual(set(after), {"id", "rawId", "type", "response", "clientExtensionResults"})
        self.assertEqual(set(after["response"]), set(before["response"]))
        self.assertEqual(after["id"], after["rawId"])
        self.assertEqual(after["clientExtensionResults"], {})
        for name, encoded in before["response"].items():
            with self.subTest(buffer=name):
                self.assertEqual(self.decode(after["response"][name]), self.decode(encoded))
        self.assertEqual(self.decode(after["rawId"]), self.f.credential_id)
        return result.stdout

    @staticmethod
    def decode(encoded: str) -> bytes:
        return base64.urlsafe_b64decode(encoded + "=" * (-len(encoded) % 4))

    def pair(self, creation_count=5, confirmation_count=6):
        f = self.f
        client = f.client("webauthn.create", creation_challenge(f.ceremony), **GREASE)
        # Serialize ONCE, then sign the challenge bound to these exact returned bytes.
        creation = self.serialize("creation", f.creation(client=client, count=creation_count))
        confirmation = self.serialize(
            "confirmation", f.confirmation(creation, count=confirmation_count, client_extra=GREASE),
        )
        return creation, confirmation

    def deny(self, creation: bytes, confirmation: bytes, reason: str):
        with self.assertRaises(EnrollmentDenied) as error:
            self.f.verify(creation, confirmation)
        self.assertEqual(error.exception.reason, reason)
        self.assertIsNone(error.exception.__cause__)

    def test_actual_node_creation_and_signed_confirmation_with_chromium_grease(self):
        for creation_count, confirmation_count in ((0, 1), (5, 6)):
            with self.subTest(counters=(creation_count, confirmation_count)):
                creation, confirmation = self.pair(creation_count, confirmation_count)
                evidence = self.f.verify(creation, confirmation)
                self.assertEqual(evidence.creation_response_digest, "sha256:" + hashlib.sha256(creation).hexdigest())
                self.assertEqual(evidence.confirmation_response_digest, "sha256:" + hashlib.sha256(confirmation).hexdigest())
                self.assertEqual(evidence.credential_public_key_cose, _b64(self.f.cose(self.f.key)))
                self.assertEqual(evidence.attestation_format, "none")
                self.assertEqual(
                    (evidence.unattested_creation_sign_count, evidence.confirmation_counter_lower_bound,
                     evidence.verified_confirmation_sign_count),
                    (creation_count, 0, confirmation_count),
                )
                self.assertFalse(evidence.execution_enabled)
                self.assertFalse(json.loads(evidence.to_json())["enrollment_statement"])
                self.assertIn("hardware_model_key_custody_and_isolation_unknown", evidence.unknown)
                self.assertIn("creation_sign_count_untrusted_not_initial_counter", evidence.unknown)
                for raw in (creation, confirmation):
                    client = json.loads(self.decode(json.loads(raw)["response"]["clientDataJSON"]))
                    self.assertEqual(client["other_keys_can_be_added_here"], GREASE["other_keys_can_be_added_here"])

    def test_modified_raw_creation_or_confirmation_binding_is_denied(self):
        creation, confirmation = self.pair()
        self.assertIn(b',"rawId"', creation)
        modified_creation = creation.replace(b',"rawId"', b', "rawId"', 1)
        self.assertEqual(json.loads(modified_creation), json.loads(creation))
        self.deny(modified_creation, confirmation, "enrollment_binding_mismatch")

        wrong_challenge = self.serialize(
            "confirmation", self.f.confirmation(
                creation, challenge=creation_challenge(self.f.ceremony), client_extra=GREASE,
            ),
        )
        self.deny(creation, wrong_challenge, "enrollment_binding_mismatch")

    def test_unresigned_client_bytes_or_authenticator_data_are_denied(self):
        creation, confirmation = self.pair()
        original = json.loads(confirmation)
        client = self.decode(original["response"]["clientDataJSON"])
        for name, changed in (
            ("respaced_client", client.replace(b',"origin"', b', "origin"', 1)),
            ("stripped_grease", self.f.client(
                "webauthn.get", self.decode(json.loads(client)["challenge"]),
            )),
        ):
            with self.subTest(mutation=name):
                self.assertNotEqual(changed, client)
                mutated = json.loads(confirmation)
                mutated["response"]["clientDataJSON"] = _b64(changed)
                transported = self.serialize("confirmation", _dump(mutated))
                self.deny(creation, transported, "enrollment_confirmation_denied")
        auth = self.decode(original["response"]["authenticatorData"])
        original["response"]["authenticatorData"] = _b64(auth[:33] + (7).to_bytes(4, "big"))
        self.deny(
            creation, self.serialize("confirmation", _dump(original)),
            "enrollment_confirmation_denied",
        )

    def test_real_signed_counter_policy_refuses_zero_and_nonincrease(self):
        for creation_count, confirmation_count in ((0, 0), (5, 5), (5, 3)):
            with self.subTest(counters=(creation_count, confirmation_count)):
                creation, confirmation = self.pair(creation_count, confirmation_count)
                self.deny(creation, confirmation, "enrollment_counter_denied")
