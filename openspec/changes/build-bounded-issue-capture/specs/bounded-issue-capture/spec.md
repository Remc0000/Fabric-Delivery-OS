## ADDED Requirements

### Requirement: Exact private issue routing
The observer SHALL require explicit owner/repository IDs and names, Boolean
private state, exact issue route/number/global ID and open issue without a PR
marker. It SHALL reuse only the existing fixed-origin GET client.

#### Scenario: Repository changes visibility before final read
- **WHEN** the final repository is public or no longer matches its pinned owner
- **THEN** no snapshot SHALL return and no replacement lookup SHALL occur

### Requirement: Bounded selected-field consistency
The observer SHALL perform at most repository/issue/issue/repository reads,
compare normalized selected fields and global issue identity, enforce bounded
snapshot size and monotonic current observation window, and deny malformed/
future fields without defaults, retries or adoption.

#### Scenario: Body changes without update timestamp changing
- **WHEN** the second body differs but the reported timestamp matches
- **THEN** the observer SHALL deny before its final repository request

### Requirement: Inert private output
The output SHALL preserve the existing normalized snapshot schema/digest and
hide private content from repr/receipt. It SHALL mark human scope unverified,
execution disabled and no registry update; attribution SHALL not grant authority.

#### Scenario: GitHub says the author is a User
- **WHEN** all observation checks pass for a User-authored issue
- **THEN** exact first substantive human scope SHALL remain independently required

### Requirement: No live activation or provenance claims
The optional observer SHALL stay outside core/model/CLI and make no write,
registry/grant join, token acquisition, poll/listener, model or worker call.
Provider/clock/policy/host/human provenance and atomic history SHALL remain unknown.

#### Scenario: Two matching reads are presented as human approval
- **WHEN** a caller obtains the capture receipt
- **THEN** it SHALL remain evidence only, not authenticated work admission
