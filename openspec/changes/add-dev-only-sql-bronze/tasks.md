## 1. Scope and specification

- [x] 1.1 Record explicit human authorization for Dev-only software, specs and synthetic tests.
- [x] 1.2 Specify versioned scope, preserved version-1 bytes and independent live gates.

## 2. Implementation

- [x] 2.1 Validate explicit version-2 development-only targets without relaxing version 1.
- [x] 2.2 Compile one Dev artifact and publish a scoped version-2 completion manifest.
- [x] 2.3 Add a synthetic Dev-only example and update the public module guide.

## 3. Verification and publication

- [x] 3.1 Verify denial, CLI, export failure and exact version-1 compatibility cases.
- [x] 3.2 Run regressions, installed-wheel checks and strict OpenSpec/document checks.
- [x] 3.3 Publish the sanitized [implementation PR #22](https://github.com/Remc0000/Fabric-Delivery-OS/pull/22) for independent human review.
- [x] 3.4 Obtain human implementation review and merge through [PR #22](https://github.com/Remc0000/Fabric-Delivery-OS/pull/22) at `359cd7dce323839eb27e032fe033427d95d731c3`.

## 4. Private manual pilot gates — completed supplied proof

- [x] 4.1 Receive supplied verification of the user-selected synthetic demo scope and exact private source/target mappings.
- [x] 4.2 Receive supplied verified owner-local runtime/source access and live schema acceptance without type or SQL-nullability changes.
- [x] 4.3 Record the original separate conditional notebook/load/validation scope authorization; the additional approval covered only the diagnostic rerun.
- [x] 4.4 Receive supplied verified completion of the approved private Dev create-only load and target-only validation, without model row access.

The [manual pilot evidence checklist](../specify-manual-owner-local-dev-pilot/tasks.md)
records completed private offline bridge/contract freeze, unchanged compiled
worker payload, actual validation Passed and byte-exact evidence readback.
Actual row counts remain private. Independent source-count equality is not
proven because the worker returns no per-table counts; hosted/native governance,
Test/Prod and promotion/deployment remain unproven.

Verification: 247 regressions passed, including 19 compiler/worker cases.
The actual installed wheel passed those 19 cases and its module entrypoint
outside the checkout with sockets forbidden. Ten strict OpenSpec changes,
42 relative document links and whitespace checks passed. Version-1 synthetic
contract/payload/complete-manifest golden digests are unchanged. These are
offline checks, not Fabric deployment or connector/source-record proof.
