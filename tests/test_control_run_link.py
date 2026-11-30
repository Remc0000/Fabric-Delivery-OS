"""Synthetic offline boundaries for the trusted control-workflow run link."""

from __future__ import annotations

import base64
from dataclasses import replace
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import unittest
from uuid import uuid4

from fabric_delivery_control_dispatch import (
    API_VERSION, BLOCKERS, DispatchContract, DispatchRequest, FixedRequest, FixedResponse,
    RunLink, RunLinkDenied, RunLinkReceipt, RunLinkStore, RunLinkTransportError,
    verify_known_run,
)


ROOT = Path(__file__).resolve().parents[1]
TEMP = ROOT / ".build" / "runtime-temp"
T0 = 1_900_000_000
RUN_ID = 424242
WORKFLOW_BYTES = b"name: control\non:\n  workflow_dispatch:\n"
JSON_HEADERS = (("Content-Type", "application/json; charset=utf-8"),)
OWNER, REPO = "Example-Org", "control-plane"
API = f"https://api.github.com/repos/{OWNER}/{REPO}"


def _digest(data: bytes) -> str:
    return "sha256:" + hashlib.sha256(data).hexdigest()


def _iso(second: int) -> str:
    return datetime.fromtimestamp(second, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


CONTRACT = DispatchContract(
    repository_owner=OWNER, repository_name=REPO, repository_id=1001,
    repository_owner_id=2002, workflow_id=3003,
    workflow_path=".github/workflows/control.yml", workflow_commit="a" * 40,
    workflow_digest=_digest(WORKFLOW_BYTES), trusted_ref="refs/heads/main",
    gate_environment="analysis-gate", environment_id=4004,
    native_policy_digest=_digest(b"native"), oidc_policy_digest=_digest(b"oidc"),
    correlation_input="fdo_correlation", max_run_age_seconds=1800,
)


def _request() -> DispatchRequest:
    return DispatchRequest(
        request_id=str(uuid4()), manifest_digest=_digest(b"manifest"),
        registry_digest=_digest(b"registry"), scope_evidence_digest=_digest(b"scope"),
        stage="analyze", not_after=T0 + 3600,
    )


def _json(value: object, status: int, request: FixedRequest, headers=JSON_HEADERS) -> FixedResponse:
    return FixedResponse(status, request.url, headers, json.dumps(value).encode("utf-8"))


class FakeGitHub:
    """Synthetic fixed-origin GitHub; records every request, contacts nothing."""

    def __init__(self, run_id: int = RUN_ID) -> None:
        self.requests: list[FixedRequest] = []
        self.run_id = run_id
        self.dispatch = lambda request: _json({
            "workflow_run_id": self.run_id,
            "run_url": f"{API}/actions/runs/{self.run_id}",
            "html_url": f"https://github.com/{OWNER}/{REPO}/actions/runs/{self.run_id}",
        }, 200, request)
        self.repository = {
            "id": 1001, "owner": {"id": 2002}, "full_name": f"{OWNER}/{REPO}",
            "archived": False, "disabled": False,
        }
        self.workflow = {"id": 3003, "path": ".github/workflows/control.yml", "state": "active"}
        self.contents = {
            "type": "file", "path": ".github/workflows/control.yml", "encoding": "base64",
            "content": base64.encodebytes(WORKFLOW_BYTES).decode("ascii"),
        }
        self.ref = {"ref": "refs/heads/main", "object": {"type": "commit", "sha": "a" * 40}}
        self.ref_after: dict | None = None
        self.run: dict = {
            "id": run_id, "repository": {"id": 1001}, "head_repository": {"id": 1001},
            "workflow_id": 3003, "path": ".github/workflows/control.yml",
            "event": "workflow_dispatch", "head_branch": "main", "head_sha": "a" * 40,
            "run_attempt": 1, "referenced_workflows": [], "status": "waiting",
            "conclusion": None, "created_at": _iso(T0), "actor": {"login": "someone"},
        }
        self.missing: set[str] = set()

    @property
    def posts(self) -> int:
        return sum(request.method == "POST" for request in self.requests)

    def send(self, request: FixedRequest) -> FixedResponse:
        self.requests.append(request)
        if request.method == "POST":
            return self.dispatch(request)
        routes = {
            API: ("repository", self.repository),
            f"{API}/actions/workflows/3003": ("workflow", self.workflow),
            f"{API}/contents/.github/workflows/control.yml?ref={'a' * 40}": ("contents", self.contents),
            f"{API}/git/ref/heads/main": (
                "ref", self.ref_after if self.posts and self.ref_after else self.ref,
            ),
            f"{API}/actions/runs/{self.run_id}": ("run", self.run),
        }
        name, body = routes.get(request.url, ("unrouted", None))
        if body is None or name in self.missing:
            return _json({"message": "Not Found"}, 404, request)
        return _json(body, 200, request)


class RunLinkTest(unittest.TestCase):
    def setUp(self) -> None:
        TEMP.mkdir(parents=True, exist_ok=True)
        self._directory = tempfile.TemporaryDirectory(dir=TEMP)
        self.directory = Path(self._directory.name)
        self.store = RunLinkStore(self.directory)
        self.clock = lambda: T0

    def tearDown(self) -> None:
        self._directory.cleanup()

    def _fresh_store(self) -> RunLinkStore:
        path = self.directory / uuid4().hex
        path.mkdir()
        return RunLinkStore(path)

    def _denied(self, reason: str, function, *args, **kwargs) -> None:
        with self.assertRaises(RunLinkDenied) as raised:
            function(*args, **kwargs)
        self.assertEqual(raised.exception.reason, reason)
        self.assertEqual(str(raised.exception), reason)

    def test_registers_exact_run_with_fixed_public_opaque_request(self) -> None:
        github, request = FakeGitHub(), _request()
        receipt = self.store.dispatch_once(CONTRACT, request, github, clock=self.clock)

        posts = [item for item in github.requests if item.method == "POST"]
        self.assertEqual(len(posts), 1)
        post = posts[0]
        self.assertEqual(post.url, f"{API}/actions/workflows/3003/dispatches")
        self.assertEqual(dict(post.headers), {
            "Accept": "application/vnd.github+json",
            "User-Agent": "fabric-delivery-control-dispatch",
            "X-GitHub-Api-Version": "2026-03-10", "Content-Type": "application/json",
        })
        body = json.loads(post.body)
        self.assertEqual(set(body), {"inputs", "ref"})
        self.assertEqual(body["ref"], "main")
        self.assertEqual(set(body["inputs"]), {"fdo_correlation"})
        self.assertRegex(body["inputs"]["fdo_correlation"], r"\A[A-Za-z0-9_-]{32}\Z")
        for private in (request.request_id, request.manifest_digest, "analyze", "sha256"):
            self.assertNotIn(private, post.body.decode("utf-8"))
        allowed = {
            API, f"{API}/actions/workflows/3003", f"{API}/git/ref/heads/main",
            f"{API}/contents/.github/workflows/control.yml?ref={'a' * 40}",
            f"{API}/actions/runs/{RUN_ID}", f"{API}/actions/workflows/3003/dispatches",
        }
        self.assertTrue({item.url for item in github.requests} <= allowed)
        self.assertEqual(github.requests[-1].url, f"{API}/git/ref/heads/main")

        link = receipt.run_link
        self.assertEqual((receipt.state, receipt.reason, link.run_id), ("RUN_REGISTERED", None, RUN_ID))
        self.assertEqual((link.run_attempt, link.dispatched_at, link.expires_at), (1, T0, T0 + 1800))
        self.assertEqual(link.repository_owner_id, "2002")
        self.assertEqual(link.dispatch_api_version, API_VERSION)
        self.assertEqual(link.dispatch_body_digest, _digest(post.body))
        self.assertFalse(receipt.execution_enabled or link.execution_enabled)
        stored = json.loads(receipt.to_json())
        self.assertEqual(stored["blockers"], list(BLOCKERS))
        self.assertEqual(stored["live_installation_authentication"], "unknown")
        self.assertEqual(stored["admission_provenance"], "caller_asserted_unauthenticated")
        self.assertEqual(RunLink.from_json(link.to_json()), link)
        self.assertEqual(RunLinkReceipt.from_json(receipt.to_json()), receipt)
        self._denied("run_link_authority_unsupported", receipt.to_approval_binding)
        self._denied("run_link_authority_unsupported", link.to_approval_binding)
        snapshot = self.store.inspect(request.request_id)
        self.assertEqual((snapshot.state, snapshot.receipt), ("RUN_REGISTERED", receipt))

    @unittest.skipIf(importlib.util.find_spec("requests") is None, "core github extra absent")
    def test_registered_link_projects_to_existing_core_record(self) -> None:
        request = _request()
        link = self.store.dispatch_once(CONTRACT, request, FakeGitHub(), clock=self.clock).run_link
        control = link.to_registered_control_run()
        self.assertEqual(
            (control.request_id, control.run_id, control.run_attempt, control.dispatched_at,
             control.policy_snapshot_digest),
            (request.request_id, RUN_ID, 1, T0, CONTRACT.native_policy_digest),
        )

    def test_repeat_and_concurrent_attempts_burn_without_second_post(self) -> None:
        github, request = FakeGitHub(), _request()
        self.store.dispatch_once(CONTRACT, request, github, clock=self.clock)
        self._denied(
            "run_link_attempt_burned", self.store.dispatch_once, CONTRACT, request, github,
            clock=self.clock,
        )
        self.assertEqual(github.posts, 1)

        store, racing, request = self._fresh_store(), FakeGitHub(), _request()
        barrier, outcomes = threading.Barrier(4), []

        def attempt() -> None:
            barrier.wait()
            try:
                outcomes.append(store.dispatch_once(CONTRACT, request, racing, clock=self.clock).state)
            except RunLinkDenied as denied:
                outcomes.append(denied.reason)

        threads = [threading.Thread(target=attempt) for _ in range(4)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(10)
        self.assertEqual(sorted(outcomes), ["RUN_REGISTERED"] + ["run_link_attempt_burned"] * 3)
        self.assertEqual(racing.posts, 1)

    def test_lost_legacy_or_ambiguous_dispatch_is_unknown_without_lookup(self) -> None:
        def raises(error):
            def send(_request):
                raise error
            return send

        cases = {
            "timeout": (raises(TimeoutError()), "run_link_dispatch_unknown"),
            "transport": (raises(RunLinkTransportError("conn reset")), "run_link_dispatch_unknown"),
            "legacy_204": (lambda r: FixedResponse(204, r.url, (), b""), "run_link_legacy_no_content"),
            "accepted_202": (lambda r: _json({}, 202, r), "run_link_dispatch_unknown"),
            "server_500": (lambda r: _json({}, 500, r), "run_link_dispatch_unknown"),
            "redirect_302": (
                lambda r: FixedResponse(302, r.url, (("Location", "https://evil.test/"),), b""),
                "run_link_dispatch_unknown",
            ),
        }
        for name, (dispatch, reason) in cases.items():
            with self.subTest(name):
                store, github, request = self._fresh_store(), FakeGitHub(), _request()
                github.dispatch = dispatch
                self._denied(reason, store.dispatch_once, CONTRACT, request, github, clock=self.clock)
                self.assertEqual(github.requests[-1].method, "POST")
                snapshot = store.inspect(request.request_id)
                self.assertEqual((snapshot.state, snapshot.reason), ("UNKNOWN", reason))
                self.assertIsNone(snapshot.receipt.observed_run_id)
                self._denied(
                    "run_link_attempt_burned", store.dispatch_once, CONTRACT, request, github,
                    clock=self.clock,
                )
                self.assertEqual(github.requests[-1].method, "POST")

    def test_malformed_or_variant_200_is_unknown(self) -> None:
        good = {
            "workflow_run_id": RUN_ID, "run_url": f"{API}/actions/runs/{RUN_ID}",
            "html_url": f"https://github.com/{OWNER}/{REPO}/actions/runs/{RUN_ID}",
        }

        def body(raw: bytes, headers=JSON_HEADERS, url=None, status=200):
            return lambda r: FixedResponse(status, url or r.url, headers, raw)

        def variant(**changes):
            return body(json.dumps(dict(good, **changes)).encode("utf-8"))

        cases = {
            "boolean_id": variant(workflow_run_id=True),
            "zero_id": variant(workflow_run_id=0),
            "string_id": variant(workflow_run_id=str(RUN_ID)),
            "oversized_id": variant(workflow_run_id=2**63),
            "float_id": body(json.dumps(good).replace(str(RUN_ID), f"{RUN_ID}.0", 1).encode()),
            "extra_field": variant(status="queued"),
            "missing_field": body(json.dumps({"workflow_run_id": RUN_ID}).encode()),
            "duplicate_key": body(b'{"workflow_run_id":1,' + json.dumps(good).encode()[1:]),
            "nonfinite": body(json.dumps(good).replace(str(RUN_ID), "NaN", 1).encode()),
            "run_url_origin": variant(run_url=f"https://evil.test/repos/{OWNER}/{REPO}/actions/runs/{RUN_ID}"),
            "run_url_other_repo": variant(run_url=f"https://api.github.com/repos/{OWNER}/other/actions/runs/{RUN_ID}"),
            "run_url_case": variant(run_url=f"https://api.github.com/repos/{OWNER.lower()}/{REPO}/actions/runs/{RUN_ID}"),
            "html_url_id": variant(html_url=f"https://github.com/{OWNER}/{REPO}/actions/runs/1"),
            "followed_redirect": body(json.dumps(good).encode(), url=f"{API}/actions/workflows/9/dispatches"),
            "content_type": body(json.dumps(good).encode(), headers=(("Content-Type", "text/html"),)),
            "api_version": body(json.dumps(good).encode(), headers=JSON_HEADERS + (
                ("X-GitHub-Api-Version-Selected", "2022-11-28"),)),
            "duplicate_header": body(json.dumps(good).encode(), headers=JSON_HEADERS * 2),
            "invalid_utf8": body(b'{"workflow_run_id":\xff}'),
            "array": body(b"[]"),
            "oversized": body(b" " * (1_048_577)),
            "wrong_type": lambda r: {"status": 200},
        }
        for name, dispatch in cases.items():
            with self.subTest(name):
                store, github, request = self._fresh_store(), FakeGitHub(), _request()
                github.dispatch = dispatch
                self._denied(
                    "run_link_response_invalid", store.dispatch_once, CONTRACT, request, github,
                    clock=self.clock,
                )
                self.assertEqual(github.requests[-1].method, "POST")
                self.assertEqual(store.inspect(request.request_id).state, "UNKNOWN")

    def test_crash_after_intent_leaves_unknown_burned_attempt(self) -> None:
        github, request = FakeGitHub(), _request()

        def crash(_request):
            raise KeyboardInterrupt

        github.dispatch = crash
        with self.assertRaises(KeyboardInterrupt):
            self.store.dispatch_once(CONTRACT, request, github, clock=self.clock)
        snapshot = self.store.inspect(request.request_id)
        self.assertEqual((snapshot.state, snapshot.reason, snapshot.receipt), (
            "UNKNOWN", "run_link_incomplete", None,
        ))
        github.dispatch = FakeGitHub().dispatch
        self._denied(
            "run_link_attempt_burned", self.store.dispatch_once, CONTRACT, request, github,
            clock=self.clock,
        )
        self.assertEqual(github.posts, 1)
        self._denied("run_link_not_registered", verify_known_run, self.store, CONTRACT, request.request_id, github)

    def test_pre_dispatch_drift_denies_without_post(self) -> None:
        def mutate(github, name, **changes):
            setattr(github, name, dict(getattr(github, name), **changes))

        cases = {
            "branch_head": (lambda g: mutate(g, "ref", object={"type": "commit", "sha": "b" * 40}), "run_link_ref_drift"),
            "annotated_tag_object": (lambda g: mutate(g, "ref", object={"type": "tag", "sha": "a" * 40}), "run_link_ref_drift"),
            "workflow_bytes": (lambda g: mutate(g, "contents", content=base64.b64encode(b"changed").decode()), "run_link_workflow_content_mismatch"),
            "workflow_disabled": (lambda g: mutate(g, "workflow", state="disabled_manually"), "run_link_workflow_mismatch"),
            "repository_owner": (lambda g: mutate(g, "repository", owner={"id": 9}), "run_link_repository_mismatch"),
            "repository_boolean_id": (lambda g: mutate(g, "repository", id=True), "run_link_response_invalid"),
            "metadata_404": (lambda g: g.missing.add("workflow"), "run_link_metadata_unavailable"),
        }
        for name, (change, reason) in cases.items():
            with self.subTest(name):
                store, github, request = self._fresh_store(), FakeGitHub(), _request()
                change(github)
                self._denied(reason, store.dispatch_once, CONTRACT, request, github, clock=self.clock)
                self.assertEqual(github.posts, 0)
                snapshot = store.inspect(request.request_id)
                self.assertEqual((snapshot.state, snapshot.reason), ("DENIED", reason))
                self._denied(
                    "run_link_attempt_burned", store.dispatch_once, CONTRACT, request, github,
                    clock=self.clock,
                )

    def test_post_dispatch_mismatch_denies_and_keeps_run_unlinked(self) -> None:
        def run(**changes):
            return lambda g: g.run.update(changes)

        cases = {
            "head_sha": (run(head_sha="b" * 40), "run_link_run_mismatch"),
            "head_branch": (run(head_branch="other"), "run_link_run_mismatch"),
            "event": (run(event="push"), "run_link_run_mismatch"),
            "rerun_attempt": (run(run_attempt=2), "run_link_run_mismatch"),
            "boolean_attempt": (run(run_attempt=True), "run_link_run_mismatch"),
            "workflow": (run(workflow_id=9), "run_link_run_mismatch"),
            "path": (run(path=".github/workflows/other.yml"), "run_link_run_mismatch"),
            "fork_head": (run(head_repository={"id": 77}), "run_link_run_mismatch"),
            "reusable": (run(referenced_workflows=[{"path": "x", "sha": "y"}]), "run_link_run_mismatch"),
            "created_before_dispatch": (run(created_at=_iso(T0 - 60)), "run_link_run_mismatch"),
            "completed": (run(status="completed", conclusion="success"), "run_link_run_state_unsupported"),
            "unknown_status": (run(status="mystery"), "run_link_run_state_unsupported"),
            "run_404": (lambda g: g.missing.add("run"), "run_link_metadata_unavailable"),
            "branch_moved_after": (
                lambda g: setattr(g, "ref_after", {"ref": "refs/heads/main", "object": {"type": "commit", "sha": "c" * 40}}),
                "run_link_ref_drift",
            ),
        }
        for name, (change, reason) in cases.items():
            with self.subTest(name):
                store, github, request = self._fresh_store(), FakeGitHub(), _request()
                change(github)
                self._denied(reason, store.dispatch_once, CONTRACT, request, github, clock=self.clock)
                self.assertEqual(github.posts, 1)
                receipt = store.inspect(request.request_id).receipt
                self.assertEqual((receipt.state, receipt.observed_run_id, receipt.run_link), (
                    "DENIED", RUN_ID, None,
                ))
                self._denied(
                    "run_link_not_registered", verify_known_run, store, CONTRACT,
                    request.request_id, github, clock=self.clock,
                )
                self.assertEqual(github.posts, 1)

    def test_returned_run_cannot_link_two_requests_or_outlive_expiry(self) -> None:
        github, first, second = FakeGitHub(), _request(), _request()
        self.store.dispatch_once(CONTRACT, first, github, clock=self.clock)
        self._denied(
            "run_link_run_replayed", self.store.dispatch_once, CONTRACT, second, github,
            clock=self.clock,
        )
        self.assertEqual(self.store.inspect(first.request_id).state, "RUN_REGISTERED")
        self.assertEqual(self.store.inspect(second.request_id).receipt.observed_run_id, RUN_ID)

        ticks = iter([T0, T0 + 5, T0 + 1800, T0 + 1800])
        store, request = self._fresh_store(), _request()
        self._denied(
            "run_link_expired", store.dispatch_once, CONTRACT, request, FakeGitHub(),
            clock=lambda: next(ticks),
        )
        expired = replace(_request(), not_after=T0)
        self._denied("run_link_expired", store.dispatch_once, CONTRACT, expired, FakeGitHub(), clock=self.clock)
        self.assertIsNone(store.inspect(expired.request_id))

    def test_strict_records_and_tampering_are_refused(self) -> None:
        github, request = FakeGitHub(), _request()
        receipt = self.store.dispatch_once(CONTRACT, request, github, clock=self.clock)
        text = receipt.to_json()
        for name, mutated in {
            "execution_enabled": text.replace('"execution_enabled":false', '"execution_enabled":true'),
            "execution_int": text.replace('"execution_enabled":false', '"execution_enabled":0'),
            "authentication": text.replace('"unknown"', '"verified"'),
            "duplicate": '{"state":"DENIED",' + text[1:],
            "extra": text[:-1] + ',"verified":true}',
            "blockers": text.replace('"execution_authority_absent"', '"cleared"'),
        }.items():
            with self.subTest(name), self.assertRaises(ValueError):
                RunLinkReceipt.from_json(mutated)
        link = receipt.run_link.to_json()
        for mutated in (
            link.replace('"run_attempt":1', '"run_attempt":true'),
            link.replace('"run_attempt":1', '"run_attempt":2'),
            link[:-1] + ',"approved":true}',
            link.replace(f'"run_id":{RUN_ID}', f'"run_id":{RUN_ID}.0'),
        ):
            with self.subTest(mutated[-40:]), self.assertRaises(ValueError):
                RunLink.from_json(mutated)

        terminal = next(self.directory.glob("*.terminal.json"))
        data = json.loads(terminal.read_text("utf-8"))
        data["run_link"]["workflow_commit"] = "b" * 40
        terminal.write_text(json.dumps(data), "utf-8")
        self._denied("run_link_record_corrupt", self.store.inspect, request.request_id)
        self._denied("run_link_record_corrupt", verify_known_run, self.store, CONTRACT, request.request_id, github)

    def test_contract_request_and_type_validation(self) -> None:
        for changes in (
            {"trusted_ref": "refs/tags/v1"}, {"trusted_ref": "refs/heads/*"},
            {"trusted_ref": "refs/heads/../main"}, {"trusted_ref": "a" * 40},
            {"repository_id": True}, {"workflow_id": "3003"}, {"repository_owner": ".."},
            {"workflow_path": "../control.yml"}, {"workflow_commit": "A" * 40},
            {"correlation_input": "bad input"}, {"max_run_age_seconds": 0},
        ):
            with self.subTest(changes), self.assertRaises(ValueError):
                replace(CONTRACT, **changes)
        for changes in ({"request_id": str(uuid4()).upper()}, {"stage": " "}, {"not_after": True}):
            with self.subTest(changes), self.assertRaises(ValueError):
                replace(_request(), **changes)
        forged = _request()
        object.__setattr__(forged, "manifest_digest", "approved")
        github = FakeGitHub()
        self._denied("run_link_invalid_inputs", self.store.dispatch_once, CONTRACT, forged, github)
        self._denied("run_link_invalid_inputs", self.store.dispatch_once, CONTRACT, _request(), object())
        self.assertEqual(github.requests, [])
        with self.assertRaises(ValueError):
            FixedRequest("GET", f"{API}/actions/runs/1", (("Authorization", "Bearer x"),))
        with self.assertRaises(ValueError):
            FixedRequest("GET", "https://evil.test/repos/x/y", ())
        secret = "SYNTHETIC_BODY_MUST_NOT_APPEAR"
        self.assertNotIn(secret, repr(FixedResponse(200, API, (), secret.encode())))
        self.assertNotIn(str(self.directory), repr(self.store))
        self.assertEqual(RunLinkDenied("free text " + secret).reason, "run_link_invalid_inputs")

    def test_known_run_verification_is_read_only_and_cannot_upgrade(self) -> None:
        github, request = FakeGitHub(), _request()
        receipt = self.store.dispatch_once(CONTRACT, request, github, clock=self.clock)
        before = {path.name: path.read_bytes() for path in self.directory.iterdir()}
        github.run.update(status="completed", conclusion="success")
        count = len(github.requests)
        observation = verify_known_run(self.store, CONTRACT, request.request_id, github, clock=lambda: T0 + 60)
        self.assertEqual((observation.run_id, observation.status, observation.conclusion), (
            RUN_ID, "completed", "success",
        ))
        self.assertEqual(observation.run_link_digest, receipt.run_link.digest)
        self.assertFalse(observation.execution_enabled)
        self.assertEqual({r.method for r in github.requests[count:]}, {"GET"})
        self.assertEqual(github.posts, 1)
        self.assertEqual(before, {path.name: path.read_bytes() for path in self.directory.iterdir()})
        self._denied("run_link_expired", verify_known_run, self.store, CONTRACT, request.request_id, github, clock=lambda: T0 + 1800)
        self._denied("run_link_contract_changed", verify_known_run, self.store, replace(CONTRACT, max_run_age_seconds=60), request.request_id, github, clock=self.clock)
        github.ref = {"ref": "refs/heads/main", "object": {"type": "commit", "sha": "d" * 40}}
        github.ref_after = github.ref
        self._denied("run_link_ref_drift", verify_known_run, self.store, CONTRACT, request.request_id, github, clock=self.clock)
        self._denied("run_link_not_registered", verify_known_run, self.store, CONTRACT, str(uuid4()), github, clock=self.clock)
        self._denied("run_link_authority_unsupported", observation.to_approval_binding)

    def test_package_import_isolation(self) -> None:
        probe = (
            "import sys\n"
            "sys.path.insert(0, sys.argv[1])\n"
            "import fabric_delivery_core\n"
            "assert 'fabric_delivery_control_dispatch' not in sys.modules\n"
            "import fabric_delivery_control_dispatch\n"
            "loaded = sorted(m for m in sys.modules if m.split('.')[0] in {\n"
            "    'requests', 'jwt', 'cryptography', 'ssl', 'http', 'urllib3', 'webauthn',\n"
            "    'fabric_delivery_authority', 'agent_framework', 'openai', 'azure'})\n"
            "assert not loaded and 'urllib.request' not in sys.modules, loaded\n"
        )
        result = subprocess.run(
            [sys.executable, "-B", "-S", "-c", probe, str(ROOT / "src")],
            capture_output=True, text=True, timeout=120, env=dict(os.environ, PYTHONPATH=""),
        )
        self.assertEqual(result.returncode, 0, result.stderr[-2000:])


if __name__ == "__main__":
    unittest.main()
