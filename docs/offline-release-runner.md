# Reusable installed offline verification runner

`scripts\verify_offline_release.py` reproduces the combined installed suite
against an explicit clean frozen checkout, exact wheel/hash, existing complete
installed environment and a **new** D: evidence directory. It installs/downloads
nothing, starts no service and makes no live acceptance or isolation claim.

Run the script **from that exact frozen checkout**, using its separately
installed Python. Required parameters:

```powershell
& $InstalledPython -B "$FrozenCheckout\scripts\verify_offline_release.py" `
  --checkout $FrozenCheckout --commit $ExactCommit `
  --wheel $ExactWheel --sha256 $WheelSha256 `
  --evidence-directory $NewEvidenceDirectory `
  --node-executable $ExistingNodeExecutable
```

All project inputs/output must be ordinary absolute D: paths, not roots,
UNC shares or reparse ancestors. The explicit existing Node tool may live
elsewhere; obtain the required permission before reading such a tool. The
script requires Windows and an installed venv, exact current runtime/authority
pins, matching Git HEAD with a clean worktree, and its own frozen script path.
Typed command arguments and supplied hashes are operator-controlled inputs,
not authenticated release authority.
The operator must already control private ancestors/ACLs for checkout, install,
fixtures and evidence. Preliminary path checks do not supply race-proof storage,
shared-host isolation or protection from another process replacing those paths.

The wheel must be bounded, unambiguous and have matching complete RECORD
membership/digests, no traversal/absolute/stream names, and exactly the checkout's
Python files. Those bytes must already match installed distribution paths under
the venv. Matching versions alone never suffice.

Prepare the real negative-script fixtures described in
[combined offline verification](combined-offline-verification.md). Missing
fixtures are visible refusals, never mocks or skip-success. Supply only the
operator-reviewed approved flat SDK wheelhouse; fixture bytes are inputs, not
fresh supply-chain attestation. Test children can perform disposable local
core-only installs and Windows junction-negative tests; this is not a production
installation workflow.

The runner creates `tests.log`, `results.json` and a private temporary directory.
It scrubs provider/credential environment values while retaining normal Windows
platform variables. Parent non-loopback connects/DNS are denied; Windows async
loopback IPC is allowed. Child/test-local guards and source-boundary checks are
not an aggregate sandbox. Tests intentionally invoke synthetic grant/dispatch/
model APIs. The report keeps that limitation, exact hashes and unknown human/
key/policy/host/live prerequisites explicit.

Exit 0 means only the entire selected offline discovery passed without skips,
installed paths/bytes remained matched and immutable logs/results were retained.
Exit 1 means a failed/errored/skipped suite or changed bytes/paths; exit 2 is a
closed local-input refusal. Unexpected operational errors remain visible.
Existing evidence is never overwritten, repaired or adopted.
