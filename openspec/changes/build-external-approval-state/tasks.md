## 1. Contract before implementation
- [x] 1.1 Specify exact narrow interfaces, fresh nonce/state/counter bindings.
- [x] 1.2 Document unsupported scope join and current-source/guard limitations.

## 2. Independent software
- [x] 2.1 Implement ordinary-local-file exact-schema SQLite state and guard.
- [x] 2.2 Persist fresh immutable challenge before presentation.
- [x] 2.3 Reverify actual unit1 chain and consume/counter/replay atomically.
- [x] 2.4 Deny/reset/recovery ambiguities without any grant or live operation.

## 3. Bounded proof
- [x] 3.1 Focused real ephemeral-crypto, denial, concurrent/fault/file tests pass.
- [x] 3.2 Zero live socket/model/authorize/enqueue and no reviewed-path edits.
- [x] 3.3 Strict OpenSpec/diff checks and source-bound ordinary D: receipts.

Evidence: 9 focused tests passed, zero skips, using the existing offline
authority Python 3.13.17 environment. Before/after hashes match in the ordinary
`results-1795989454791497700.json` receipt and corresponding log/manifest under
`.build/authority-state-unit-20261129/`. Imports/AST/whitespace and strict change
validation passed; unit1, dependencies and parent paths were not edited.
No immutable attestation, real enrollment, authenticated context or Windows
directory/power-loss durability is asserted. Original state static review found
no high-confidence vulnerabilities and did not run tests/artifact checks.
The surgical literal-prefix fix and added `sqliteXtrig` regression await the
parent's narrow delta confirmation; no rerun of static review is claimed.

## 4. Outside this unit
- [ ] 4.1 Independent review and explicit software acceptance.
- [ ] 4.2 Authenticated hosting/context/enrollment and fresh scope join.
- [ ] 4.3 Separately accepted importer/live integration and recovery policy.
