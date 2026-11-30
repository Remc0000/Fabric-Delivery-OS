# Editing an agent's instructions and skills

**Yes: both are configuration, not hardcoded agent personalities.** The current
interfaces support editable runtime instruction text and local role/skill JSON.
They do not yet provide a deployed crew, live skill loader, management UI or
automatic reload of edited Markdown files.

## What you can edit

| Input | Existing interface | Effect |
| --- | --- | --- |
| How an agent should work and respond | `AgentRuntimeConfig.instructions`, or `runtime.instructions` in an `AgentHostConfig` JSON file | The direct-model adapter passes this text as agent instructions |
| Which allowed skills a role selects | `RoleSkillProfile` JSON: ordered `selections`, qualified references and optional exact revisions | The offline resolver creates a new immutable supplied-skill snapshot |
| Which skills/sources are permitted or required | A separate `RoleSkillPolicy` JSON | Constrains selection; adding a profile entry cannot grant a new capability |
| Skill guidance itself | Exact supplied `SkillArtifact.content` and matching content digest | Changes the resolved snapshot, not an already approved run |

Use one reviewed configuration/profile per role or specialization as needed;
the nickname is not the runtime role or identity. Wendy is a useful display
name, not a new `role_id`. No eight-VM topology or new model deployment follows.

## Improve the wording without rewriting code

For example, the editable
[`wendy.instructions.md`](../examples/agent-guidance/wendy.instructions.md)
asks for observable facts, explicit uncertainties, concrete acceptance criteria
and short questions instead of invented business rules. It is an authoring
example, not an installed role or a security control.

Today the runtime reads the `instructions` string from its strict JSON config,
not an `instructions_file` property. A trusted operator can import a separate
UTF-8 Markdown file using the existing typed API:

```python
from dataclasses import replace
from pathlib import Path

from fabric_delivery_core.agent_host import AgentHostConfig

host = AgentHostConfig.from_json(
    Path(r"D:\PrivateInstallation\host.json").read_text(encoding="utf-8")
)
guidance = Path(
    r"D:\PrivateInstallation\agents\wendy.instructions.md"
).read_text(encoding="utf-8").strip()
candidate = replace(host, runtime=replace(host.runtime, instructions=guidance))
```

These are operator-supplied example paths, not files created by installation.
The snippet only constructs a new in-memory candidate: it writes no config,
touches no ledgers and starts no agent. The import removes outer whitespace;
the existing runtime requires nonempty, trimmed UTF-8 instructions within its
input-byte bound. Skill artifact bytes are a separate contract and must not be
trimmed or normalized this way. Do not print private config.
Do not add an unknown `instructions_file` JSON key or edit a live approved
config in place and expect its worker binding to remain valid.

## Change the selected skills

[`wendy.skills.synthetic.json`](../examples/agent-guidance/wendy.skills.synthetic.json)
is a valid example of the existing profile shape. Its `demo` reference is inert,
not an installed Fabric skill or an approved source. An operator must supply a
matching allowed/required policy and real reviewed catalog bytes before
resolution can succeed. A null revision selects the newest eligible **supplied**
candidate; it does not fetch or update anything.

See the [working resolver example](offline-role-skills.md) for policy/catalog
construction, exact pins, quarantine, explicit fallback and immutable snapshots.
Selecting a skill does **not** make its tools available: the current analysis
adapter still uses `tools=None`, and automatic skill-to-prompt loading is not
implemented. Editing instructions can improve behavior, not repair missing
authentication, data, tools or runtime wiring.

## When changes take effect

Save and review a new candidate configuration/profile and resolve new skill
snapshots **before** approving its next run. Instruction changes alter the
runtime worker digest; profile/skill changes alter the skill snapshot digest.
Existing approved or running requests keep their exact frozen bindings.
Changes do not retroactively rewrite a run, revive a consumed grant or authorize
an automatic retry.

Instructions and skills are guidance, never IAM or approval controls. Human
gates, permitted resources/data/tools, budgets and isolation remain enforced
outside the model. Keep installation profiles, detailed guidance and actual
snapshots private; put no credentials or source records in them.
