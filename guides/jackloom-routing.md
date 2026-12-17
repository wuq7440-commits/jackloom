# JackLoom Routing

JackLoom can be installed for one user or one project and
is invoked with `$jackloom`. It routes work to the smallest workflow that can
preserve the required business decisions and verification evidence.

## Select a mode

Add one directive after `$jackloom` when you want to choose explicitly:

```text
Mode: auto | solo | analyze | fast | vertical | parallel
```

`auto` starts in Solo. Budgets only limit delegation. A user-selected mode takes precedence over automatic
routing.

| Mode | Use it for | What happens |
| --- | --- | --- |
| `solo` | Explicit single-agent request | Zero delegates. Report any required independent review as pending. |
| `fast` | A small, known, single-behavior change | The root works directly and runs focused verification. |
| `vertical` | A coupled schema-to-API-to-test or equivalent business chain | The root decides the contract. One owner implements the full chain. |
| `parallel` | Independent workstreams with a written frozen contract | The root assigns non-overlapping ownership after freezing the contract. |
| `analyze` | You want evidence before choosing | Root prepares the Routing Card. An independent Scout is opt-in. |
| `auto` | You did not choose a mode | Stay solo except for a concrete diagnostic blocker, valuable independent work, explicit collaboration or mandatory review. |

## Auto routing examples

| Request and evidence | Expected behavior |
| --- | --- |
| Draft a message for a migration or show its diff | Root only. No change is being delivered. |
| Commit a label fix in AuthConfig with an unrelated unstaged migration | Root checks staged scope and leaves the migration alone. |
| Push several commits including an unreviewed permission change | Check the outgoing range and require independent review for the permission change. |
| Commit an already approved migration with identical behavior and dependencies | Reuse matching independent evidence if the project allows it. |
| Push after a relevant dependency changed | Reassess the affected behavior and review any uncovered high-risk interactions. |
| Project requires fresh review or user asks for independent review | Follow the requirement even for a small diff. |
| Explicit Solo with an unmet approval gate | Keep the gate pending and report it without delegation. |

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
`.agents` directory. For global use, follow the
[global setup guide](../README.md#global-setup) and check for duplicate skills.

When a target contains the legacy `astra-orchestrator` directory, the
installer installs JackLoom first and then offers to remove the legacy
directory. The default is to keep it. It refuses automatic removal when the
legacy directory is a symbolic link, junction, or contains one.
