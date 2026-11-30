## ADDED Requirements

### Requirement: Exact existing release inputs
The runner SHALL require a clean exact frozen checkout/script, matching bounded
wheel SHA256/RECORD/check-out/installed Python bytes, exact installed optional
pins and actual local script/Node fixtures. It SHALL not download, install missing
dependencies or substitute successful skips.

#### Scenario: Hash matches but RECORD is corrupted
- **WHEN** the wheel's supplied outer hash matches but its RECORD does not
- **THEN** the runner SHALL refuse before executing tests or creating evidence

### Requirement: No evidence adoption
The runner SHALL require ordinary absolute D: project paths and a new evidence
directory. It SHALL deny root, UNC, traversal/reparse or existing-evidence
inputs without repair, overwrite or broad cleanup.

#### Scenario: Evidence already exists
- **WHEN** the selected output contains an existing report
- **THEN** the runner SHALL refuse and preserve its original bytes

### Requirement: Honest offline outcomes
The runner SHALL retain actual test logs/results, exact hashes, skips/failures
and source/installed/child/loopback boundaries. Exit zero SHALL require complete
offline discovery without skips and unchanged installed/test bytes and paths.

#### Scenario: Local suite reports a skipped optional dependency
- **WHEN** discovery otherwise succeeds but a test is skipped
- **THEN** the runner SHALL report offline failure rather than complete proof

### Requirement: No live authority
The runner SHALL scrub credential environment and guard parent non-loopback
network while preserving required Windows IPC. It SHALL not claim child
isolation, zero synthetic API calls, policy/key/identity provenance, human
acceptance, live grants or deployment.

#### Scenario: Synthetic grant APIs are exercised
- **WHEN** existing offline suites invoke synthetic authorization/dispatch
- **THEN** the evidence SHALL distinguish those software calls from live authority
