# Ordinary patched Windows runtime: bounded local proof

**Actual local software installation, not a deployed Azure host or live
authorization.** The earlier CPython 3.13 proofs remain offline-only. The earlier
3.14 embeddable stage remains separate; it was not modified into a substitute
for ordinary Python/venv.

## Publisher artifact and ordinary installation

The authenticated [PSF Windows index](https://www.python.org/ftp/python/index-windows.json)
selected exactly `PythonCore`, `pythoncore-3.14-64`, version `3.14.10`, standard
GIL AMD64. The standard runtime archive was
`https://www.python.org/ftp/python/3.14.10/python-3.14.10-amd64.zip`, SHA256
`cc28026a650970cc1570bb127312f1f9634eb67abfe157ae6ca1acbbc627d091`.
The retained raw index, archive hash, safe bounded extraction and valid Python
Software Foundation signatures on `python.exe` and `python314.dll` were checked.
Actual `Lib\venv`/`Lib\ensurepip` exist; no embeddable `_pth` substitution was used.

The [official offline-install documentation](https://docs.python.org/3.14/using/windows.html#offline-installs)
permits extracting standard runtime ZIPs and directly invoking their executable
without registering an installation. All acquisition/extraction/install/cache/
temporary project paths stayed on D:. No manager, registry/PATH change or
system-wide interpreter installation was requested.

The exact frozen [existing INSTALL](../scripts/install-private-agent-host.ps1)
created a new ordinary venv with that actual base interpreter. It used the
previously verified 33 ABI-compatible SDK wheels, with before/after hashes,
exact metadata, pip check and console/digest verification. No CP313 native
wheel or site-packages was reused in CP314.

The first INSTALL really completed, but its private recorder incorrectly
compared the script's **two** output lines (status and digest) with one string.
Its original recorder/log and completed installation were retained. Correcting
only the recorder and using a second distinct new destination produced an
actual retained successful INSTALL receipt. No existing destination was retried,
adopted, reset or deleted; the repository installer itself was unchanged.

## Exact installed regression and default START

The same unaccepted code commit
`0e04dd30e866ee4c1d7a25aa0d4801b0b010ccaa` and whole wheel SHA256
`66c0959bb0661a90e47dd800f825288d96fc32ae327dc10c597097a5628a42d1`
were used, not a newly inferred release. The complete runner first visibly
refused missing authority dependencies. Eight compatible authority wheels
were retained/reused; the one missing standard-GIL CP314 `cbor2==6.3.0` wheel
was acquired only from the approved protected Python feed with an exact
advertised required hash:
`3ca1f8070af8f44ea4a196b9b788818ebe9eb4345a130999201965c03e6b0713`.
No public PyPI fallback, source distribution or new dependency version was used.

The actual [frozen verification runner](offline-release-runner.md) then passed
**567 cases across all 39 modules**, zero failures/errors/skips, with runtime
and authority dependencies present. All **44 Python files/eight packages/
49 RECORD entries** matched frozen/wheel/install bytes. Source/test/harness/Node
bytes remained unchanged and loaded package paths were installed paths. Parent
guards recorded nine permitted Windows loopback IPC connects and zero DNS/
outbound attempts. Synthetic grant/dispatch/model APIs and some frozen
source/script/Node children are intentionally exercised: not zero API calls,
aggregate child isolation or an installed-only-child claim.

A separate actual default [START](../scripts/start-private-agent-host.ps1)
returned **exit 3**, `PREFLIGHT_LOCAL_PASS_LIVE_BLOCKED`, against four new empty
synthetic stores. Configuration and all four database bytes remained unchanged;
no output was produced. Direct parent preflight API socket/grant/freeze/enqueue/
model guards recorded zero calls. Those guards are not an aggregate child-effect
claim. No `RunOne`, real inputs, real grants or real identity was supplied.

## Gates that this does not clear

Private Azure host provisioning/hardening/ACLs/durable disk, actual managed
identity/model authentication, native GitHub AND WebAuthn authority, first
substantive human scope, custody/current pins/policy/clock, issuer/importer,
human implementation review, source classification, cost envelope, exact
infrastructure/security/risk decisions and live Silver acceptance remain
separate. A patched shared local interpreter is not a trusted deployed host.
No cloud resource, listener, agent, paid model call or Fabric operation started.

The same verified inputs were subsequently staged into a [private relative-path
offline kit](offline-patched-host-kit.md). A third fresh installation used only
kit bytes and matched all installed Python/RECORD bytes and distribution versions
from this full proof. That is input-portability evidence, not another 567-case
run, a public release or acceptance of a second adopter.
