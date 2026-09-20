# JackLoom Routing

JackLoom is installed per project at `.agents/skills/jackloom/SKILL.md` and
is invoked with `$jackloom`. It routes work to the smallest workflow that can
preserve the required business decisions and verification evidence.

## Select a mode

Add one directive after `$jackloom` when you want to choose explicitly:

```text
Mode: auto | analyze | fast | vertical | parallel
```

`auto` is the default. A user-selected mode takes precedence over automatic
routing.

| Mode | Use it for | What happens |
| --- | --- | --- |
| `fast` | A small, known, single-behavior change | The root works directly and runs focused verification. |
| `vertical` | A coupled schema-to-API-to-test or equivalent business chain | One root owns discovery, decisions, implementation, and verification. |
| `parallel` | Independent workstreams with a written frozen contract | The root assigns non-overlapping ownership after freezing the contract. |
| `analyze` | You want evidence before choosing | A read-only Routing Scout returns a Routing Card; the root then selects a mode. |
| `auto` | You did not choose a mode | The root uses `fast` when clear, otherwise asks the Scout to assess coupling. |

## Routing Scout

The Scout reuses the existing read-only `explorer` profile. It does not edit
files, invent an API, define domain behavior, or launch other agents.

```text
$jackloom

Mode: analyze
Assess whether this screenshot-driven admin CRUD change should be vertical or
parallel. Do not implement it yet.
```

Its response is a Routing Card containing the relevant execution path,
coupling evidence, contract status, genuine independent workstreams, a
recommended mode, and focused verification commands. The root owns the final
decision.

## Parallel contract

Before a worker is created in `parallel` mode, the root must publish:

```text
Frozen Contract
- Goal and non-goals
- Inputs, outputs, and public behavior
- Shared names, enums, schemas, and error semantics
- Owned files/subsystems for each worker
- Integration order and acceptance commands
```

If a worker would need to infer a field, enum, relation, validation rule, or
API behavior that another worker also needs, the contract is not frozen. Use
`vertical` instead.

## Installation and legacy migration

The normal installer copies JackLoom into the selected target project's
`.agents` directory. It does not make JackLoom global. For global use, copy
the folder manually to `~/.agents/skills/jackloom/`.

When a target contains the legacy `astra-orchestrator` directory, the
installer installs JackLoom first and then offers to remove the legacy
directory. The default is to keep it. It refuses automatic removal when the
legacy directory is a symbolic link, junction, or contains one.
