## Why

The separately authorized 2026-11-29 software continuation needs reusable
private Windows host assets, not a deployment or a full platform bootstrap.
An existing Python SDK runtime alone does not connect authoritative READY work
to a bounded one-shot worker or establish installation provenance.

## What Changes

- Add a separate `fabric-delivery-agent` console interface: read-only
  `preflight --config FILE`, public `framework-digest`, and privileged explicit
  `run-one --config FILE --request OPAQUE_REF`.
- Bind installed framework bytes, runtime/config worker digest, exact protected
  prompt bytes and existing private coordinator records before one-shot execution.
- Coordinate complete actual usage against the bound price; unknown outcomes
  retain the reservation and burned claim. No bootstrap, retry or refunds.
- Add code-only offline local-wheel INSTALL and default-preflight START scripts,
  a conspicuously synthetic config and an operator guide.
- Require a fresh second synthetic installation as acceptance evidence, recorded
  only after main supplies actual results. Main now reports both fresh
  installations passing local preflight, source/installed suites of 397 passes
  each without skips and all 24 installed package Python files matching source.
  Human review and every live gate remain pending.

## Capabilities

### New Capabilities

- `private-agent-host`: Trusted single-host, analysis-only dispatch of existing
  authorized READY work, with reusable offline packaging assets.

### Modified Capabilities

None. Existing offline CLI and legacy ledger schemas remain unchanged.

## Impact

This asset worker owns only the two new scripts, private-host guide/example and
this change directory. Main owns root documentation/configuration, packaging and
exports; separate builders own core and tests. Exact new APIs must be confirmed
from the builder report, not guessed from parallel implementation.

No cloud/VM/GitHub/Fabric/model/source/real-state access, credentials, role grants,
service/scheduler activation, package installation execution or deployment is
authorized here. Existing installed SDK evidence concerns the prior runtime;
it is not private-host source/installation/live acceptance.
