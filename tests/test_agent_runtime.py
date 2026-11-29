"""Bounded runtime tests; synthetic process liveness is not model shutdown proof."""

from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, replace
import json
import multiprocessing
from pathlib import Path
import shutil
import threading
import time
import unittest
from unittest.mock import patch
from uuid import uuid4

from fabric_delivery_core import agent_runtime as runtime
from fabric_delivery_core.dispatch import DispatchClaim, DispatchProfile
from runtime_synthetic_worker import (
    SYNTHETIC_DIGEST, VALID_PACKET, competing_host, stalling_child, valid_child,
)
from test_authorization import manifest


class AgentRuntimeTests(unittest.TestCase):
    def setUp(self):
        self.directory = Path.cwd() / ".test-state" / str(uuid4())
        self.directory.mkdir(parents=True)
        self.addCleanup(self.clean_directory)
        self.config = runtime.AgentRuntimeConfig(
            endpoint="https://synthetic-runtime.openai.azure.com",
            deployment="synthetic-model", api_version="2026-01-01",
            tenant_id=str(uuid4()), managed_identity_client_id=str(uuid4()),
            managed_identity_object_id=str(uuid4()), instructions="Synthetic only.",
            max_input_bytes=1024, max_output_tokens=8, max_output_bytes=64,
        )
        # The adapter is concurrently owned by the parent. Do not hash its bytes.
        self.digest_patch = patch.object(
            runtime, "runtime_worker_digest", return_value=SYNTHETIC_DIGEST,
        )
        self.digest_patch.start()
        self.addCleanup(self.digest_patch.stop)

    def clean_directory(self):
        shutil.rmtree(self.directory)
        try:
            self.directory.parent.rmdir()
        except OSError:
            pass

    def bundle(self, seconds=10):
        now = int(time.time())
        prompt = "immutable synthetic prompt"
        profile = DispatchProfile(
            SYNTHETIC_DIGEST, runtime.sha256_digest(b"budget"),
            runtime.sha256_digest(b"price"), "synthetic-model", "synthetic-v1",
            "2026-11", "USD", 12, 1, seconds,
        )
        request = replace(
            manifest(), action="analyze", input_digest=runtime.sha256_digest(prompt.encode()),
            execution_profile_digest=profile.digest,
            permitted_effects=("model:invoke", "private:result"),
            created_at=now - 10, expires_at=now + 120,
        )
        claim = DispatchClaim(
            request.request_id, str(uuid4()), str(uuid4()),
            request.digest, profile.digest, now + 90,
        )
        return request, profile, claim, self.config, prompt

    def rebind(self, bundle, *, request=None, profile=None, config=None, prompt=None):
        old_request, old_profile, claim, old_config, old_prompt = bundle
        profile = profile if profile is not None else old_profile
        request = request if request is not None else old_request
        request = replace(request, execution_profile_digest=profile.digest)
        claim = replace(claim, manifest_digest=request.digest, profile_digest=profile.digest)
        return (
            request, profile, claim, config if config is not None else old_config,
            prompt if prompt is not None else old_prompt,
        )

    def run_once(self, bundle, cancellation=None):
        return runtime.run_agent_once(
            *bundle, private_directory=self.directory, cancellation=cancellation,
        )

    def path(self, bundle, suffix):
        return self.directory / f"runtime-{bundle[2].execution_id}.{suffix}.json"

    def packet_supervisor(self, packet):
        def supervise(config, prompt, path, deadline, seconds, cancellation):
            runtime._write_new(path, packet)
        return supervise

    def assert_failed(self, bundle, reason):
        intent = json.loads(self.path(bundle, "intent").read_bytes())
        result = json.loads(self.path(bundle, "result").read_bytes())
        self.assertEqual(intent["execution_id"], bundle[2].execution_id)
        self.assertEqual(result["status"], "failed")
        self.assertEqual(result["reason"], reason)
        self.assertNotIn("text", result)
        self.assertNotIn("result_digest", result)

    def assert_replay_unchanged(self, bundle):
        before = {p.name: p.read_bytes() for p in self.directory.glob(
            f"runtime-{bundle[2].execution_id}.*.json"
        )}
        with patch.object(runtime, "_supervise") as provider:
            with self.assertRaisesRegex(runtime.RuntimeDenied, "^runtime_replay$"):
                self.run_once(bundle)
            provider.assert_not_called()
        after = {p.name: p.read_bytes() for p in self.directory.glob(
            f"runtime-{bundle[2].execution_id}.*.json"
        )}
        self.assertEqual(after, before)

    def test_success_preserves_nonzero_usage_and_durable_digest(self):
        bundle = self.bundle()
        with patch.object(
            runtime, "_supervise", side_effect=self.packet_supervisor(VALID_PACKET),
        ) as provider:
            result = self.run_once(bundle)
        provider.assert_called_once()
        self.assertEqual(
            (result.text, result.input_tokens, result.output_tokens, result.total_tokens),
            ("synthetic answer", 3, 2, 5),
        )
        expected = runtime.sha256_digest(runtime._canonical(VALID_PACKET).encode())
        self.assertEqual(result.result_digest, expected)
        stored = json.loads(self.path(bundle, "result").read_bytes())
        self.assertEqual(stored["status"], "completed")
        self.assertEqual(stored["result_digest"], expected)
        self.assert_replay_unchanged(bundle)

    def test_binding_drift_is_denied_before_provider_and_cannot_be_restored(self):
        for change in (
            "prompt", "instructions", "worker", "profile", "claim-profile",
            "claim-manifest", "request", "tool-snapshot", "skill-snapshot",
        ):
            with self.subTest(change=change):
                original = self.bundle()
                request, profile, claim, config, prompt = original
                if change == "prompt":
                    prompt += " changed"
                elif change == "instructions":
                    config = replace(config, instructions="Changed synthetic instructions.")
                elif change == "worker":
                    profile = replace(profile, worker_digest=runtime.sha256_digest(b"drift"))
                    request, profile, claim, config, prompt = self.rebind(
                        original, profile=profile,
                    )
                elif change == "profile":
                    profile = replace(profile, max_tokens=11)
                elif change == "claim-profile":
                    claim = replace(claim, profile_digest=runtime.sha256_digest(b"drift"))
                elif change == "claim-manifest":
                    claim = replace(claim, manifest_digest=runtime.sha256_digest(b"drift"))
                elif change == "request":
                    claim = replace(claim, request_id=str(uuid4()))
                else:
                    request = replace(request, **{
                        change.replace("-", "_") + "_digest": runtime.sha256_digest(b"drift"),
                    })
                changed = request, profile, claim, config, prompt
                digest = runtime.sha256_digest(b"configuration drift") if change == "instructions" \
                    else SYNTHETIC_DIGEST
                with patch.object(runtime, "runtime_worker_digest", return_value=digest), \
                        patch.object(runtime, "_supervise") as provider:
                    with self.assertRaisesRegex(
                        runtime.RuntimeDenied, "^runtime_binding_changed$",
                    ):
                        self.run_once(changed)
                    provider.assert_not_called()
                self.assert_failed(changed, "runtime_binding_changed")
                self.assert_replay_unchanged(original)

    def test_effect_denials_precede_provider_and_are_permanent(self):
        for changes in (
            {"action": "deploy"}, {"permitted_effects": ("private:result",)},
            {"permitted_effects": ("model:invoke",)},
            {"permitted_effects": ("arbitrary:tool",)},
        ):
            with self.subTest(changes=changes):
                original = self.bundle()
                denied = self.rebind(original, request=replace(original[0], **changes))
                with patch.object(runtime, "_supervise") as provider:
                    with self.assertRaisesRegex(
                        runtime.RuntimeDenied, "^runtime_effect_not_permitted$",
                    ):
                        self.run_once(denied)
                    provider.assert_not_called()
                self.assert_failed(denied, "runtime_effect_not_permitted")
                self.assert_replay_unchanged(original)

    def test_bounds_expiry_and_utf8_input_denied_before_provider(self):
        for case, reason in (
            ("calls", "runtime_bounds_mismatch"),
            ("tokens", "runtime_bounds_mismatch"),
            ("runtime", "runtime_bounds_mismatch"),
            ("manifest-expiry", "runtime_expired"),
            ("claim-deadline", "runtime_expired"),
            ("future", "runtime_expired"),
            ("utf8", "runtime_input_too_large"),
        ):
            with self.subTest(case=case):
                original = self.bundle()
                request, profile, claim, config, prompt = original
                if case == "calls":
                    profile = replace(profile, max_calls=2)
                elif case == "tokens":
                    config = replace(config, max_output_tokens=13)
                elif case == "runtime":
                    profile = replace(profile, max_runtime_seconds=1801)
                elif case == "manifest-expiry":
                    request = replace(request, expires_at=int(time.time()) - 1)
                elif case == "claim-deadline":
                    claim = replace(claim, deadline=int(time.time()) - 1)
                elif case == "future":
                    request = replace(request, created_at=int(time.time()) + 30)
                else:
                    prompt = "é" * 32
                    config = replace(config, max_input_bytes=64)
                    request = replace(request, input_digest=runtime.sha256_digest(prompt.encode()))
                denied = self.rebind(
                    (request, profile, claim, config, prompt),
                    request=request, profile=profile,
                )
                with patch.object(runtime, "_supervise") as provider:
                    with self.assertRaisesRegex(runtime.RuntimeDenied, f"^{reason}$"):
                        self.run_once(denied)
                    provider.assert_not_called()
                self.assert_failed(denied, reason)
                self.assert_replay_unchanged(original)

    def test_missing_private_directory_never_starts_provider(self):
        with patch.object(runtime, "_supervise") as provider:
            with self.assertRaisesRegex(runtime.RuntimeDenied, "^runtime_storage_failed$"):
                runtime.run_agent_once(
                    *self.bundle(), private_directory=self.directory / "missing",
                )
            provider.assert_not_called()
        self.assertEqual(list(self.directory.iterdir()), [])

    def test_precancel_never_spawns_and_is_durable(self):
        bundle = self.bundle()
        cancellation = threading.Event()
        cancellation.set()
        with patch.object(runtime.multiprocessing, "get_context") as spawn:
            with self.assertRaisesRegex(runtime.RuntimeDenied, "^runtime_cancelled$"):
                self.run_once(bundle, cancellation)
            spawn.assert_not_called()
        self.assert_failed(bundle, "runtime_cancelled")
        self.assert_replay_unchanged(bundle)

    def test_supervision_and_closed_child_failures_never_write_success(self):
        for reason in (
            "runtime_timed_out", "runtime_cancelled", "runtime_provider_failed",
            "runtime_launch_failed", "runtime_termination_unconfirmed",
        ):
            with self.subTest(reason=reason):
                bundle = self.bundle()
                with patch.object(
                    runtime, "_supervise", side_effect=runtime.RuntimeDenied(reason),
                ):
                    with self.assertRaisesRegex(runtime.RuntimeDenied, f"^{reason}$"):
                        self.run_once(bundle)
                self.assert_failed(bundle, reason)
                self.assert_replay_unchanged(bundle)
        bundle = self.bundle()
        with patch.object(runtime, "_supervise", side_effect=self.packet_supervisor(
            {"reason": "runtime_sdk_unavailable"},
        )):
            with self.assertRaisesRegex(runtime.RuntimeDenied, "^runtime_sdk_unavailable$"):
                self.run_once(bundle)
        self.assert_failed(bundle, "runtime_sdk_unavailable")
        self.assert_replay_unchanged(bundle)

    def test_usage_requires_strict_ints_nonnegative_counts_and_matching_sum(self):
        packets = [
            {**VALID_PACKET, name: value}
            for name in ("input_tokens", "output_tokens", "total_tokens")
            for value in (None, True, False, "2", 2.0, -1, 2**63)
        ]
        packets += [
            {**VALID_PACKET, "total_tokens": 6},
            {**VALID_PACKET, "input_tokens": 0, "total_tokens": 2},
            {**VALID_PACKET, "output_tokens": 0, "total_tokens": 3},
            {**VALID_PACKET, "input_tokens": 0, "output_tokens": 0, "total_tokens": 0},
        ]
        for packet in packets:
            with self.subTest(packet=packet):
                bundle = self.bundle()
                with patch.object(
                    runtime, "_supervise", side_effect=self.packet_supervisor(packet),
                ):
                    with self.assertRaisesRegex(runtime.RuntimeDenied, "^runtime_usage_unknown$"):
                        self.run_once(bundle)
                self.assert_failed(bundle, "runtime_usage_unknown")
                self.assert_replay_unchanged(bundle)

    def test_nonfinite_json_packet_constants_are_rejected_before_usage(self):
        for name in ("input_tokens", "output_tokens", "total_tokens"):
            for value in (float("nan"), float("inf"), -float("inf")):
                with self.subTest(name=name, value=value):
                    bundle = self.bundle()
                    packet = {**VALID_PACKET, name: value}
                    with patch.object(
                        runtime, "_supervise", side_effect=self.packet_supervisor(packet),
                    ):
                        with self.assertRaisesRegex(
                            runtime.RuntimeDenied, "^runtime_response_invalid$",
                        ):
                            self.run_once(bundle)
                    self.assert_failed(bundle, "runtime_response_invalid")
                    self.assert_replay_unchanged(bundle)

    def test_unknown_usage_and_invalid_response_shape_are_not_success(self):
        for packet in (
            {"text": "synthetic answer"},
            {**VALID_PACKET, "extra": "tool"},
            {**VALID_PACKET, "text": False},
            {**VALID_PACKET, "text": "   "},
            {"reason": "private unrecognized provider error"},
        ):
            with self.subTest(packet=packet):
                bundle = self.bundle()
                with patch.object(
                    runtime, "_supervise", side_effect=self.packet_supervisor(packet),
                ):
                    with self.assertRaisesRegex(
                        runtime.RuntimeDenied, "^runtime_response_invalid$",
                    ):
                        self.run_once(bundle)
                self.assert_failed(bundle, "runtime_response_invalid")
                self.assert_replay_unchanged(bundle)

    def test_actual_token_budgets_and_utf8_output_byte_bound(self):
        for packet, reason in (
            ({**VALID_PACKET, "input_tokens": 11, "total_tokens": 13},
             "runtime_token_bound_exceeded"),
            ({**VALID_PACKET, "output_tokens": 9, "total_tokens": 12},
             "runtime_token_bound_exceeded"),
            ({**VALID_PACKET, "text": "é" * 33}, "runtime_output_too_large"),
        ):
            with self.subTest(packet=packet):
                bundle = self.bundle()
                with patch.object(
                    runtime, "_supervise", side_effect=self.packet_supervisor(packet),
                ):
                    with self.assertRaisesRegex(runtime.RuntimeDenied, f"^{reason}$"):
                        self.run_once(bundle)
                self.assert_failed(bundle, reason)
                self.assert_replay_unchanged(bundle)
        bundle = self.bundle()
        packet = {"text": "é" * 32, "input_tokens": 4, "output_tokens": 8, "total_tokens": 12}
        with patch.object(runtime, "_supervise", side_effect=self.packet_supervisor(packet)):
            result = self.run_once(bundle)
        self.assertEqual((len(result.text.encode()), result.total_tokens), (64, 12))

    def raw_supervisor(self, raw):
        def supervise(config, prompt, path, deadline, seconds, cancellation):
            with path.open("xb") as stream:
                stream.write(raw)
        return supervise

    def test_malformed_and_oversized_private_packets_fail_closed(self):
        for raw, reason in (
            (b"{", "runtime_response_invalid"),
            (b"\xff", "runtime_response_invalid"),
            (b"[]", "runtime_response_invalid"),
            (b"null", "runtime_response_invalid"),
            (b" " * (64 * 6 + 4097), "runtime_output_too_large"),
        ):
            with self.subTest(raw=raw[:20]):
                bundle = self.bundle()
                with patch.object(runtime, "_supervise", side_effect=self.raw_supervisor(raw)):
                    with self.assertRaisesRegex(runtime.RuntimeDenied, f"^{reason}$"):
                        self.run_once(bundle)
                self.assert_failed(bundle, reason)
                self.assert_replay_unchanged(bundle)

    def test_duplicate_payload_keys_are_rejected_not_last_value_wins(self):
        bundle = self.bundle()
        raw = (
            b'{"text":"first","text":"synthetic answer",'
            b'"input_tokens":3,"output_tokens":2,"total_tokens":5}'
        )
        with patch.object(runtime, "_supervise", side_effect=self.raw_supervisor(raw)):
            with self.assertRaisesRegex(runtime.RuntimeDenied, "^runtime_response_invalid$"):
                self.run_once(bundle)
        self.assert_failed(bundle, "runtime_response_invalid")
        self.assert_replay_unchanged(bundle)

    def test_unhashable_child_reason_fails_closed_and_persists_failure(self):
        for value in ([], {}):
            with self.subTest(value=value):
                bundle = self.bundle()
                with patch.object(runtime, "_supervise", side_effect=self.packet_supervisor(
                    {"reason": value},
                )):
                    with self.assertRaisesRegex(
                        runtime.RuntimeDenied, "^runtime_response_invalid$",
                    ):
                        self.run_once(bundle)
                self.assert_failed(bundle, "runtime_response_invalid")
                self.assert_replay_unchanged(bundle)

    def test_unpaired_surrogate_output_fails_closed_and_persists_failure(self):
        bundle = self.bundle()
        with patch.object(runtime, "_supervise", side_effect=self.packet_supervisor(
            {**VALID_PACKET, "text": "\ud800"},
        )):
            with self.assertRaisesRegex(runtime.RuntimeDenied, "^runtime_response_invalid$"):
                self.run_once(bundle)
        self.assert_failed(bundle, "runtime_response_invalid")
        self.assert_replay_unchanged(bundle)

    def test_config_rejects_credentials_default_auth_tools_and_unsafe_endpoints(self):
        base = asdict(self.config)
        documents = [
            {**base, key: value} for key, value in (
                ("api_key", "synthetic-not-a-key"),
                ("credential", "DefaultAzureCredential"),
                ("authentication", "default"),
                ("tools", ["shell:synthetic-command"]),
                ("tool_choice", "auto"), ("callback", "arbitrary:tool()"),
            )
        ]
        documents += [
            {k: v for k, v in base.items() if k != key}
            for key in (
                "tenant_id", "managed_identity_client_id", "managed_identity_object_id",
            )
        ]
        documents += [
            {**base, "endpoint": value} for value in (
                "http://synthetic.openai.azure.com",
                "https://localhost", "https://127.0.0.1",
                "https://synthetic.openai.azure.com/v1",
                "https://synthetic.openai.azure.com?api-key=synthetic",
                "https://user:synthetic@synthetic.openai.azure.com",
                "https://synthetic.openai.azure.com:443",
                "https://synthetic.openai.azure.com.evil.invalid",
            )
        ]
        documents += [
            {**base, key: value} for key, value in (
                ("tenant_id", ""), ("managed_identity_client_id", None),
                ("managed_identity_object_id", "00000000-0000-0000-0000-000000000000"),
                ("deployment", "model;arbitrary:tool()"), ("api_version", ""),
                ("schema_version", True), ("max_input_bytes", True),
                ("max_output_bytes", 0), ("max_output_tokens", 0),
            )
        ]
        with patch.object(runtime, "_supervise") as provider:
            for data in documents:
                with self.subTest(data=data):
                    with self.assertRaises(ValueError):
                        runtime.AgentRuntimeConfig.from_json(json.dumps(data))
            raw = self.config.to_json()
            with self.assertRaises(ValueError):
                runtime.AgentRuntimeConfig.from_json(
                    raw[:-1] + ',"endpoint":"https://other.openai.azure.com"}',
                )
            provider.assert_not_called()
        self.assertEqual(list(self.directory.iterdir()), [])

    def owned_process_cleanup(self, process):
        try:
            if process.is_alive():
                process.terminate()
                process.join(5)
            if process.is_alive():
                process.kill()
                process.join(5)
            self.assertFalse(process.is_alive(), "owned synthetic process survived cleanup")
        finally:
            process.close()

    def hosts(self, bundle, claims):
        context = multiprocessing.get_context("spawn")
        ready, results = context.Queue(), context.Queue()
        start = context.Event()
        processes = []
        try:
            for claim in claims:
                args = (str(self.directory), bundle[0], bundle[1], claim,
                        bundle[3], bundle[4], ready, start, results)
                process = context.Process(target=competing_host, args=args)
                processes.append(process)
                process.start()
            pids = [ready.get(timeout=20) for _ in processes]
            self.assertEqual(len(set(pids)), len(processes))
            start.set()
            outcomes = [results.get(timeout=20) for _ in processes]
            for process in processes:
                process.join(10)
                self.assertFalse(process.is_alive())
                self.assertEqual(process.exitcode, 0)
            return outcomes
        finally:
            start.set()
            for process in processes:
                self.owned_process_cleanup(process)
            for queue in (ready, results):
                queue.close()
                queue.join_thread()

    def test_two_independent_local_hosts_one_intent_one_callback(self):
        bundle = self.bundle()
        outcomes = self.hosts(
            bundle, (bundle[2], replace(bundle[2], claim_id=str(uuid4()))),
        )
        self.assertCountEqual(outcomes, [("completed", 5), ("denied", "runtime_replay")])
        self.assertEqual(len(list(self.directory.glob("*.intent.json"))), 1)
        self.assertEqual(len(list(self.directory.glob("callback-*.json"))), 1)
        self.assertEqual(
            json.loads(self.path(bundle, "result").read_bytes())["status"], "completed",
        )

    def test_restarted_host_new_claim_id_same_execution_cannot_replay(self):
        bundle = self.bundle()
        self.assertEqual(self.hosts(bundle, (bundle[2],)), [("completed", 5)])
        before = {p.name: p.read_bytes() for p in self.directory.iterdir()}
        new_claim = replace(bundle[2], claim_id=str(uuid4()))
        self.assertEqual(self.hosts(bundle, (new_claim,)), [("denied", "runtime_replay")])
        self.assertEqual({p.name: p.read_bytes() for p in self.directory.iterdir()}, before)

    def observe_stop(self, observations):
        original = runtime._stop

        def stop(process):
            pid, was_alive = process.pid, process.is_alive()
            original(process)
            observations.append((pid, was_alive, process.is_alive(), process.exitcode))
        return stop

    def test_real_spawn_stalling_child_deadline_kills_owned_process_no_retry(self):
        bundle = self.bundle(seconds=2)
        observations = []
        started = time.monotonic()
        with patch.object(runtime, "_foundry_child", stalling_child), \
                patch.object(runtime, "_stop", side_effect=self.observe_stop(observations)):
            with self.assertRaisesRegex(runtime.RuntimeDenied, "^runtime_timed_out$"):
                self.run_once(bundle)
        self.assertLess(time.monotonic() - started, 8)
        self.assertEqual(len(observations), 1)
        pid, was_alive, alive_after, exitcode = observations[0]
        self.assertIsInstance(pid, int)
        self.assertTrue(was_alive)
        self.assertFalse(alive_after)
        self.assertIsNotNone(exitcode)
        marker = Path(str(self.path(bundle, "payload")) + ".started.json")
        self.assertEqual(json.loads(marker.read_bytes())["pid"], pid)
        self.assert_failed(bundle, "runtime_timed_out")
        self.assert_replay_unchanged(bundle)

    def test_real_spawn_parent_cancellation_kills_owned_child_no_retry(self):
        bundle = self.bundle(seconds=2)
        observations = []
        cancellation = threading.Event()
        marker = Path(str(self.path(bundle, "payload")) + ".started.json")

        def cancel_after_child_started():
            expires = time.monotonic() + 1.8
            while not marker.is_file() and time.monotonic() < expires:
                time.sleep(0.01)
            cancellation.set()

        with ThreadPoolExecutor(max_workers=1) as pool:
            watcher = pool.submit(cancel_after_child_started)
            with patch.object(runtime, "_foundry_child", stalling_child), \
                    patch.object(runtime, "_stop", side_effect=self.observe_stop(observations)):
                with self.assertRaisesRegex(runtime.RuntimeDenied, "^runtime_cancelled$"):
                    self.run_once(bundle, cancellation)
            watcher.result(timeout=5)
        self.assertEqual(len(observations), 1)
        pid, was_alive, alive_after, exitcode = observations[0]
        self.assertTrue(was_alive)
        self.assertFalse(alive_after)
        self.assertIsNotNone(exitcode)
        self.assertEqual(json.loads(marker.read_bytes())["pid"], pid)
        self.assert_failed(bundle, "runtime_cancelled")
        self.assert_replay_unchanged(bundle)

    def test_real_spawn_valid_synthetic_child_has_nonzero_usage_and_no_retry(self):
        bundle = self.bundle(seconds=10)
        observations = []
        with patch.object(runtime, "_foundry_child", valid_child), \
                patch.object(runtime, "_stop", side_effect=self.observe_stop(observations)):
            result = self.run_once(bundle)
        self.assertEqual((result.input_tokens, result.output_tokens, result.total_tokens), (3, 2, 5))
        self.assertEqual(len(observations), 1)
        self.assertFalse(observations[0][2])
        self.assertEqual(observations[0][3], 0)
        self.assert_replay_unchanged(bundle)


if __name__ == "__main__":
    unittest.main()
