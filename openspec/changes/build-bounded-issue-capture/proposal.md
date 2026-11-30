# Bound private issue capture without work admission

## Why
The existing intake accepts explicit normalized snapshots only. A separately
bounded observer can produce compatible private data without converting
GitHub metadata or mutable text into human authorization.

## Changes
Add an optional lazy read-only capture unit reusing the existing fixed-origin
GET client. Pin explicit owner/repository IDs/names, private/open issue route,
double-read identity/content, observation window and selected snapshot size.
Return private data and an inert digest receipt, not an automatic registry join.

## Non-goals
No live capture during development, polling, listener, token minting, new
permission, source/model call, issue write, human scope verifier, registry/
grant/ledger join, worker activation or full platform acceptance.

## Capabilities
### New Capabilities
- `bounded-issue-capture`: read-only exact private issue observation.
### Modified Capabilities
- None. Existing client, snapshot schema, offline intake and core APIs unchanged.
