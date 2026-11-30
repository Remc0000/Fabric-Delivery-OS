# Combined installed software evidence

The unaccepted aggregate at code commit
`7b8b720cc7c0c8aafd7ec2de15bf7d6f7769919a` passed **548 tests across all
37 existing test modules**, zero failures/errors/skips, in one installed
Windows CPython 3.13 environment with both optional runtime and authority
dependencies present. This is offline software evidence, not a complete OS,
released installer, live identity, hosting or deployment acceptance.

The exact wheel SHA256 is
`0f4be792a63740f69e0cb2214c544cf9346bb8eb5c82041b6d51f3798bef3982`.
All 42 Python files across seven packages and 47 RECORD entries were checked
against frozen source and installed bytes before the aggregate run; installed
Python and test bytes were unchanged afterward. Actual harness, logs, package
maps, cache checks and run reports remain in the author's private evidence,
not public logs or a signed attestation.

## What the run covered

Existing authorization, spend, registry, coordinator, skill selection, native/
OIDC evidence, broker, host/runtime/SDK HTTP mocks, scripts, Bronze/Silver,
fresh scope, enrollment, browser transport, local ceremony state and delegated
operator-token suites ran together. SDK absence was not treated as a skip.
Existing local synthetic grant/dispatch/model APIs are intentionally exercised;
there is **no zero-call claim for those software APIs**.

The parent harness scrubbed credential/provider environment variables and
forbade non-loopback connects and DNS. Nine loopback connects were permitted
for Windows asynchronous IPC; no blocked outbound connect/DNS attempt occurred.
This is not process isolation or a complete child-process effect aggregate.
Child tests rely on their own synthetic fixtures/guards. No paid provider,
live Fabric/source or actual authority operation is established.

Main package/module paths were installed, with tests-only `PYTHONPATH`.
Some import-boundary children deliberately use frozen `src`; Node serializers
and PowerShell scripts are frozen checkout assets, not wheel contents. Separate
installed lazy-import/path checks are distinct from those source-boundary cases.

## Reproducing the bounded suite

Use a frozen reviewed checkout and a distinct local installed environment.
Install the exact wheel and the declared `runtime`/`authority` extras from
approved verified local wheels. Preserve pinned versions; absent dependencies
are failures or visible skips, never successful SDK proof.

Supply an existing Node executable through `ENROLLMENT_NODE_EXE`; the interop
suite never downloads it. Set `TEMP`/`TMP` to a new ordinary D: directory and
disable bytecode writes. For installed-package evidence, run outside source
with only the frozen `tests` directory in `PYTHONPATH`.

The Windows negative-script tests deliberately require real local fixtures at
the frozen checkout's `.build\runtime-venv`, `.build\private-host-wheel` and
`.build\private-host-sdk-wheels` paths. Supply an actual fresh Python venv,
the exact current wheel and the complete approved flat SDK wheelhouse there.
Do not substitute mocks, links, a fabricated executable or skips. The scripts
also require the normal `OS=Windows_NT` environment value; retain this harmless
platform variable when scrubbing credentials.

Run existing `unittest` discovery over `tests\test_*.py`; apply explicit
outbound-network guards and keep retained logs/results separately. These
instructions are test setup, not a production installation/service bootstrap.
The author's first aggregate attempt lacked the required script fixtures;
the next scrubbed `OS` and caused early platform refusals. Both failed receipts
were retained; neither is the passing 548-case result. Supplying actual fixtures
and restoring the real Windows platform value fixed the harness without any
implementation/test changes.

CPython 3.13 here is **offline only**: the separate patched live-host runtime,
policy/key provenance, human reviews, enrollment custody, authenticated ingress,
GitHub mapping, grant import, infrastructure/security gates and live Silver
acceptance remain independent and incomplete.
