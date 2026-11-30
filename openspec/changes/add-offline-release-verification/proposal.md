# Reproduce exact installed offline evidence

## Why
The complete aggregate test proof was retained privately, but adopters need a
repository-owned explicit runner rather than reconstructing an ad-hoc harness.

## Changes
Add a stdlib CLI asset that validates an exact clean frozen checkout, bounded
wheel/RECORD/installed bytes and optional pins before existing offline discovery.
Require real local fixtures and new immutable D: evidence. Guard parent outbound
network, scrub credentials and retain source/child/loopback limitations.

## Non-goals
No dependency acquisition, installer, service, production sandbox, CI privilege,
release acceptance, live identity, grant conversion, cloud/Fabric or model call.

## Capabilities
### New Capabilities
- `offline-release-verification`: reusable exact installed offline evidence.
### Modified Capabilities
- None. Existing core/state/runtime APIs and immutable tested code remain unchanged.
