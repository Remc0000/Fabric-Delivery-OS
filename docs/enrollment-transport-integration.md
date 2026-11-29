# Synthetic enrollment transport regression

`tests/test_enrollment_transport_integration.py` joins the actual
`examples/enrollment-client.mjs` serializers to the source enrollment verifier.
It reuses existing ephemeral P-256/CBOR/COSE fixtures, retains exact Node creation
stdout once, then signs the creation-bound fresh confirmation. Every transported
buffer is compared byte-for-byte; both responses carry the exact known Chromium
GREASE member.

Four focused tests cover two accepting counter pairs (0->1, 5->6), changed raw
creation/challenge bindings, unresigned client/authenticator edits, and three
signed counter refusals. Outer confirmation JSON is not itself signed; changing
whitespace there alone is not expected to invalidate its signature.

Run from the D: worktree with installed crypto dependencies, source/test
`PYTHONPATH`, and an absolute `ENROLLMENT_NODE_EXE` (Node >=18):

```powershell
$env:PYTHONPATH="$PWD\src;$PWD\tests"
$env:ENROLLMENT_NODE_EXE='C:\Program Files\nodejs\node.exe'
$env:ENROLLMENT_OPENSPEC_EXE='C:\Users\revandam\AppData\Roaming\npm\node_modules\@fission-ai\openspec\bin\openspec.js'
$env:TEMP="$PWD\.build\transport-crypto-proof\tmp"
$env:TMP=$env:TEMP
& 'D:\Fabric-Delivery-OS\.build\authority-unit1-20261129\venv\Scripts\python.exe' -B -m unittest discover -s tests -p test_enrollment_transport_integration.py -v
& $env:ENROLLMENT_NODE_EXE $env:ENROLLMENT_OPENSPEC_EXE validate verify-enrollment-browser-crypto-transport --strict --no-interactive
```

The private `.build\transport-crypto-proof\run_proof.py` records source/harness
hashes and commands before execution, then logs and structured results. Missing
Node or crypto dependencies fail, never skip. No installs are needed. Python
effect guards and the Node helper's allowlisted environment/network/browser
guards bound these tests; they do not establish security isolation on this
shared host.

This is ordinary unsigned synthetic software evidence, not installed-wheel
proof, a real browser/authenticator ceremony, hardware/custody proof, operator
authentication, root pin, initial state, grant, enrollment issuance or live
acceptance. Human implementation review remains pending.

For retained results use the same environment and invoke the private harness:
`python -B .build\transport-crypto-proof\run_proof.py` with that pinned Python
executable. OpenSpec is run through its installed native Node CLI; the rejected
PowerShell-script launcher attempt is retained as explicitly invalid evidence,
not worked around through a policy override.
