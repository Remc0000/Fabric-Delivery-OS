# Bounded Dev Fabric bootstrap proof

On 2026-11-26 the human separately authorized owner-local inspection and creation
of one new Dev workspace and one schema-enabled Lakehouse. The existing active
trial and its region were explicitly selected; an invalid hyphenated Lakehouse
name was corrected with human approval before any write.
See [the scope and checklist](../openspec/changes/bootstrap-fabric-dev-pilot/tasks.md).

## What was actually verified

The workspace was created with explicit assignment to the selected existing
capacity. Direct readback confirmed its name, capacity ID and completed assignment.
The Lakehouse was created through the type-specific API with
`creationPayload.enableSchemas: true`; direct readback confirmed its name and
default `dbo` schema.

The SQL analytics endpoint was `InProgress` at the immediate readback and
subsequently reported provisioning `Success`. This is service metadata, not
proof that a SQL query, notebook job or source load has succeeded.
Within that original bootstrap scope, no notebook, Spark session, Bronze table,
source records, role/identity grant, schedule, paid capacity start or new trial
was requested.

Actual item IDs, capacity/account mapping and receipt remain private installation
evidence. The author's resources are not shared defaults or a service for adopters.
The command used the separately permitted owner-local CLI profile for bootstrap,
not an agent identity or execution of a native deployment approval.

## Reusable setup boundary

Another installation must independently authorize its exact target names,
existing capacity/region and administrative identity. Verify absence and
permissions before creation; never substitute a trial, start a paid capacity or
change unrelated resources from a successful readiness check.

Lakehouse names must start with a letter and contain only letters, digits and
underscores, up to 123 characters. Workspaces have a different naming rule:
do not silently change a Lakehouse name to match a workspace.
Schema support must be explicitly enabled in the REST creation payload.
See the [official Lakehouse creation guidance](https://learn.microsoft.com/fabric/data-engineering/create-lakehouse)
and [schema-enabled REST guidance](https://learn.microsoft.com/fabric/data-engineering/lakehouse-schemas#create-a-lakehouse-with-schemas-using-the-rest-api).

Track accepted operations, poll the same operation with a deadline, and retain
partial created resources if a later step fails. Do not retry POST blindly or
automatically delete/reassign resources. Tokens must never enter public Git or
model prompts; keep full responses/private mappings off public Git and unapproved
model/tool routes. The actual setup command is
not published as a released, supported installer.

## SQL-to-Bronze remains a separate scope

The existing [compiler/worker contract](sql-bronze-module.md) still needs exact
private SQL metadata: approved server/database, source schemas/tables, ordered
columns/types/nullability, new target tables and finite row/time limits. Identity,
Key Vault references and effective source/target permissions must be verified;
do not provide secret values or source records to an agent.

At bootstrap creation the compiler required distinct real Dev/Test/production
mappings. The subsequent approved [Dev-only compiler contract](../openspec/changes/add-dev-only-sql-bronze/proposal.md)
is implemented on main: version 2 binds only Dev, while version 1 retains its
exact three-stage requirements and exported bytes. This bootstrap does not
authorize later environments, invented IDs or promotion of a Dev-only release.

Obtain independent exact notebook deployment and source-read/data-load decisions.
Resource creation alone proves neither SQL authentication nor fixed-worker
behavior, hosted agents, execution-grant joining or delivery acceptance.

The later [manual owner-local Dev pilot documentation PR #23](https://github.com/Remc0000/Fabric-Delivery-OS/pull/23)
records separately authorized completed load and target-only validation in
supplied sanitized evidence. It does not retroactively make this original
metadata-only bootstrap a load proof. Hosted/native approval, Test/Prod,
promotion and independent source-count equality remain unproven. No private
pilot evidence was inspected for this documentation reconciliation.
