## 1. Specification and operator documentation

- [x] 1.1 Expand the existing proposal and add design, schema metadata and requirements.
- [x] 1.2 Write the reusable trusted-only operator guide with safe setup, state and reconciliation limits.
- [x] 1.3 Confirm exact stable API fields with the existing builder; synchronize documentation.

## 2. Authorized software implementation (builder-owned)

- [x] 2.1 Implement strict immutable analysis registration and separate safe schema-1 storage.
- [x] 2.2 Implement evaluating intent, native/OIDC/native verification, binding freshness and replay refusal.
- [x] 2.3 Implement execution-disabled joined evidence and closed snapshot/denial behavior.
- [x] 2.4 Implement external-grant-only handoff with preparing intent before four-file enqueue.
- [x] 2.5 Preserve optional-dependency isolation, existing schemas/CLIs and unsupported conversion.

## 3. Actual proof only

- [x] 3.1 Supply synthetic registration/JSON/schema/path/alias/reopen denial tests.
- [x] 3.2 Supply mocked verification order, digest drift, time bounds, replay and registry-revalidation tests.
- [x] 3.3 Supply external-grant exact binding/TTL and no-auth-register/authorize tests.
- [x] 3.4 Supply handoff intent, concurrency/crash/receipt-loss and no-retry/adopt/refund tests.
- [x] 3.5 Supply base-import optional-dependency isolation and regression evidence.
- [x] 3.6 Run strict OpenSpec validation for this change, relative-guide link and whitespace checks.
- [x] 3.7 Record parent-supplied final test counts and limitations without extrapolation.
- [x] 3.8 Record builder-supplied AST parsing, fresh-import isolation and sanitized denial fallback checks.
- [x] 3.9 Record parent-reported 32 passing focused native/handoff tests and stable API/import checks.
- [x] 3.10 Record independent five-test fresh import/offline CLI isolation evidence.
- [x] 3.11 Clarify extras-on-explicit-bound-record use and remaining handoff TTL against builder-reported contract.

Checked boxes record bounded software proof supplied by the builder, independent
test owners and parent, not human acceptance or live authorization. This
documentation worker performed static checks only, with no source/test edits,
test execution, installation or real-state/live operations.

Static evidence, 2026-11-29: `openspec validate build-native-approval-broker
--type change --strict --no-interactive` passed. Local read-only checks passed
for all six owned files, eight relative links, trailing whitespace and final
newlines; scoped `git diff --check` passed. The existing builder confirmed the
listed API fields and native API-body/read-sequence digest comparison.

### Final parent-supplied proof, 2026-11-29

| Check | Actual supplied result |
| --- | --- |
| Full source suite | 442 passed, zero skips, 116.399 seconds |
| Full clean installed suite | 442 passed, zero skips, 115.864 seconds |
| Package/source comparison | All 26 packaged Python files match source |
| Fresh offline wheel installation | Installer exit 0 using 33 approved local wheels |
| Fresh base import | No Requests/JWT/cryptography/Agent Framework/Azure/OpenAI/httpx2/Spark loads |

Source and installed runs executed in parallel with separate D: TEMP directories.
The installed suite ran outside checkout with tests-only `PYTHONPATH`.
The **45 new cases** (32 native/handoff, five isolation, eight host-script) are
included in each 442-test suite, not additional tests to add to those totals.
No real model, GitHub or real installation-state operation occurred.

The independent isolation suite also supplied its focused result: five passed,
zero errors/failures/skips in 5.379 seconds. Guarded fresh `-B -S` imports,
execution-disabled valid offline entrypoint, four refused offline-CLI authority
invocations and three refused agent-CLI invocations caused no broker construction,
handoff, worker calls or private argument echoes. Host-script evidence comprises
eight cases and 31 actual local refusals; older-Python refusal remains unproved
in the prior host checklist's item 3.6. This does not weaken the host requirement
or claim complete prior-host negative coverage.

Earlier builder checks supplied AST parsing, fresh-import isolation and sanitized
denial fallback. Six top-level broker/handoff exports are integrated; synthetic
framework digests must bind actual current source bytes dynamically.
Software review's two initial findings were withdrawn by the reviewer after
exact-contract clarification: historical external approval/not-after and
optional dependencies on explicit bound-record decoding. Documentation was
corrected; no significant correctness bug or source fix was reported.

All results above are bounded software/synthetic/packaging evidence only.
They do not establish human authentication-to-grant authority, production host
IAM/storage, live federation, provider execution or software acceptance.

## 4. Human and live gates (not authorized by this continuation)

- [x] 4.1 Record human review/acceptance through PR #26, squash commit `186d5c55f8e4368d3843dc4f232542b7abf7f4eb`, on 2026-11-29. Software acceptance supplies no native grant or live activation.
- [ ] 4.2 Separately authorize and prove private authenticated ingress, source/policy authority and the external human-authentication-to-grant issuer.
- [ ] 4.3 Prove disabled administrative bypass, human credential separation, exact runtime App provenance and private input binding.
- [ ] 4.4 Separately approve/prove live control/OIDC delivery, Azure federation, IAM/ACLs, durable storage and reconciliation.
- [ ] 4.5 Obtain separate runtime-host activation and any actual model/source/Fabric execution approvals.

PR #25 accepts prior private-host software only. No new hosting/model/identity
choice, attestation scheme, live credential, real grant or production activation
is authorized here. Reconciliation and live gates have no automatic implementation.
