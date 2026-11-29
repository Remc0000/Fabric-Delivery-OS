"""Importable Windows-spawn fixtures: synthetic local data, never a provider."""

import os
from pathlib import Path
import time
from unittest.mock import patch

from fabric_delivery_core import agent_runtime as runtime


SYNTHETIC_DIGEST = runtime.sha256_digest(b"runtime test worker, not Foundry")
VALID_PACKET = {
    "text": "synthetic answer", "input_tokens": 3,
    "output_tokens": 2, "total_tokens": 5,
}


def stalling_child(config, prompt, payload_path):
    """Publish owned PID evidence, then stall until the parent terminates us."""
    runtime._write_new(
        Path(str(payload_path) + ".started.json"), {"pid": os.getpid()},
    )
    time.sleep(60)


def valid_child(config, prompt, payload_path):
    """Publish nonzero usage without importing any SDK or opening a socket."""
    runtime._write_new(payload_path, VALID_PACKET)


def competing_host(directory, manifest, profile, claim, config, prompt,
                   ready, start, results):
    """An independent local host sharing only one private execution directory."""
    def supervise(config, prompt, payload_path, deadline, seconds, cancellation):
        runtime._write_new(
            Path(directory) / f"callback-{claim.execution_id}.json",
            {"execution_id": claim.execution_id},
        )
        runtime._write_new(payload_path, VALID_PACKET)

    with patch.object(runtime, "runtime_worker_digest", return_value=SYNTHETIC_DIGEST), \
            patch.object(runtime, "_supervise", side_effect=supervise):
        ready.put(os.getpid())
        if not start.wait(20):
            raise RuntimeError("synthetic host start timed out")
        try:
            result = runtime.run_agent_once(
                manifest, profile, claim, config, prompt,
                private_directory=directory,
            )
            results.put(("completed", result.total_tokens))
        except runtime.RuntimeDenied as exc:
            results.put(("denied", exc.reason))
