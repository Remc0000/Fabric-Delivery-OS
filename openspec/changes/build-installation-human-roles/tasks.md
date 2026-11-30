## 1. Partial declared human-role software substep

- [x] 1.1 Inspect existing core JSON, immutable-record and identifier patterns and umbrella human-role evidence.
- [x] 1.2 Implement explicit typed schema-1 role policy and complete declared assignments with no authentication or authority.
- [x] 1.3 Implement solo sharing and only explicitly configured different-human pair validation with conflict denials.
- [x] 1.4 Add synthetic strict-input, nonhuman/Boolean-ID, immutability and separation behavioral tests.
- [x] 1.5 Run focused unittest and strict noninteractive OpenSpec validation, recording bounded results.
- [x] 1.6 Document direct-import API, proposed source exports and partial scope for parent integration.

## 2. Outside this substep

- [x] 2.1 Record parent integration and human acceptance through PR #27 at `f8ed086c6b9a9ffd60bbdb5c0d0be538ad6d2c4c`; the original worker performed no commit, push or PR.
  - [x] 2.1.1 Integrate the nine declared-role exports into the package and synchronize root status/umbrella scope; bounded human software review is accepted.
- [ ] 2.2 Complete umbrella installation task 2.1 separately; this change does not complete it.
- [ ] 2.3 Authenticate native humans/current policy, prove credential and gate provenance, and integrate independent operation approvals separately.
- [ ] 2.4 Separately implement and authorize live installation/IAM/bootstrap/execution; declarations cannot enable it.

## Bounded evidence (2026-11-29)

- Existing D: runtime interpreter with `-B`, D: TEMP/TMP and `PYTHONPATH=src;tests`
  passed all seven new `test_installation_contract` cases, with no skips.
- `openspec validate build-installation-human-roles --strict --no-interactive`
  passed using the existing local OpenSpec command, without package installation.
- A fresh direct-import/documented-example check passed with socket connections
  forbidden; no Agent Framework, Azure Identity, OpenAI, httpx2 or PySpark SDK
  modules loaded, and the report stayed execution-disabled/authentication-unknown.
- These are synthetic declaration checks, not full task 2.1 or live installation
  evidence. No existing source/tests, package exports, CLI or umbrella tasks changed.
