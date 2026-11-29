## Context

The umbrella `human-authorization/spec.md` distinguishes seven human roles and
allows explicitly configured solo or organizational separation. Umbrella design
section 5 permits an initiating solo human to approve; agents never hold human
credentials. This substep validates declarations only and proves neither fact.

## Goals / Non-Goals

Goals: immutable complete assignments, strict private JSON, explicit pair policy,
closed separation denials and permanently inert reports.

Non-goals: full installation schema/bootstrap, verified identity, OAuth/IAM,
effective native gate membership, current policy administration, approvals,
grants, dispatch, storage, cloud reads or deployment.

## Decisions

- Reuse the core's canonical JSON, positive numeric reference and strict JSON
  duplicate/nonfinite helpers; standard-library-only and no new CLI.
- Explicit `schema_version` on policy and enclosing contract; no field defaults.
  Nested fixed records have exact fields and inherit their enclosing schema.
- Freeze nested records with slots and tuples. The validator rechecks structural
  fields because frozen Python values are not a privileged-caller security fence.
- Exactly seven known role assignments; match explicit installation IDs between
  declaration and policy. Do not infer human IDs from names, logins or tokens.
- Accept only asserted `human` kind with positive signed-64-bit GitHub user ID.
  A dishonest human label remains undetectable here; authentication is unknown.
- Solo requires explicit empty pairs. Separated requires an explicit nonempty
  pair set; only listed pairs require distinct IDs. Reject self-pairs and duplicate
  unordered pairs; never impose all-unique role membership.
- Parsing/constructing a declaration establishes structural validity, not pair
  satisfaction. The pure validator denies any shared-ID required pair before
  returning a declared-valid report. No report implies authority.
- Canonical array order stays significant for byte digests, consistent with
  existing role-skill snapshots. Reordering declarations creates a new binding.
- Private repr/closed errors omit supplied IDs. Successful reports carry only
  digest and fixed offline/authentication-unknown/execution-disabled markers.

## Risks / Trade-offs

This cannot identify accounts deceptively labeled human or verify native policy
and initiating-human provenance. Positive IDs are references, not human credentials.
No Boolean flag clears those blockers. Reports are locally constructible
observations, not signed evidence. Full installation and per-operation
authorization require separate implementation and gates.
