---
name: jackloom
description: Route project work into fast, vertical, or parallel execution. Use when a coding task needs an explicit execution decision, a routing analysis, or coordinated subagents. Do not use for a simple question with no repository work.
---

# JackLoom

JackLoom is a project-scoped task router. It chooses the smallest workflow
that preserves correctness: direct execution for simple work, one owner for
coupled work, and collaboration only after boundaries are real.

The user always chooses the mode when they specify one. Never override an
explicit user choice merely because a task spans several files.

## Invocation and modes

Invoke the skill with `$jackloom`. The user may add one directive near the
start of the request:

```text
Mode: auto | analyze | fast | vertical | parallel
```

If no directive is supplied, use `auto`.

| Mode | Use it when | Agent behavior |
| --- | --- | --- |
| `fast` | The requested change is small, its path is known, and it has one clear behavior. | Root works directly. Do not create agents for ceremony. |
| `vertical` | Business decisions, data shape, validation, API behavior, and tests form one dependent chain. | One root owns the chain end to end. |
| `parallel` | At least two workstreams are independent and their shared contract is frozen. | Root defines the contract, then delegates bounded ownership. |
| `analyze` | The user asks for evidence before choosing an execution mode. | Run the read-only Routing Scout first; root then selects a mode. |
| `auto` | The task has no explicit mode. | Root makes a light triage and calls Scout only when needed. |

`analyze` is a decision phase, not an implementation mode. After its Routing
Card is returned, the root states the selected execution mode and follows it.

## Routing gate

Do not use file count, module count, or the need to inspect a repository as a
delegation rule. Those are signals to assess coupling, not evidence that work
can be parallelized.

Choose `fast` when all are true:

- the root can identify the likely implementation path without a broad search;
- the request has one intended behavior and no unresolved business decision;
- it does not change a persisted schema, public contract, permission boundary,
  or external integration; and
- an appropriate focused verification is known.

Choose `vertical` when any are true:

- fields, enums, relationships, state transitions, or acceptance behavior are
  still being decided;
- one change must stay consistent across schema, DTO/model, validation,
  service, API, UI, and tests;
- an implementation agent would need to re-derive the same business decision
  as another agent; or
- merging parallel changes would require the root to resolve competing domain
  interpretations.

Choose `parallel` only when all are true:

- there are at least two independently valuable workstreams;
- their inputs, outputs, shared names, error semantics, and acceptance checks
  are frozen in writing;
- each workstream has an explicit file or subsystem owner; and
- no worker needs to infer a decision owned by another worker.

For `auto`, the root first checks the four `fast` conditions. If they clearly
hold, use `fast`. Otherwise, start the Routing Scout before selecting
`vertical` or `parallel`.

## Routing Scout

The Routing Scout is a logical role implemented with the existing read-only
`explorer` agent profile. It is not an implementation agent and it does not
own architecture.

Use it for `Mode: analyze`, or for `Mode: auto` when the routing decision is
not clear from the request and a small targeted read can resolve it.

Give the Scout this bounded contract:

```text
Objective: recommend an execution mode for this task from repository evidence.
Scope: only the relevant modules, call paths, configuration, and tests.
Constraints: read-only; do not edit files; do not design an API; do not split
the work; do not start other agents; do not treat file count as parallelism.
Deliverable: one Routing Card in the format below.
Acceptance: every conclusion names evidence or is explicitly uncertain.
```

The Scout returns exactly this concise Routing Card:

```text
Routing Card
1. Relevant files, modules, and execution/data path
2. Shared business decisions and coupling evidence
3. Contract status: frozen / incomplete / unknown
4. Independent workstreams, if any, with file ownership
5. Recommended mode: fast / vertical / parallel
6. Risks, unknowns, and focused verification commands
```

The root evaluates the card. A Scout recommendation is evidence, not a
binding decision. The root must not launch workers until it has selected the
mode and, for `parallel`, published the frozen contract.

## Execution rules

### Fast

The root performs the focused repository work, implementation, and targeted
verification directly. Do not launch an explorer, worker, tester, or reviewer
solely because the task is called "complex" or touches more than one file.

### Vertical

The root owns the full dependent slice: discovery, domain decisions,
implementation, and verification. A read-only Scout may run before the slice
when the user requested `analyze`; otherwise, do not offload the core chain.

An independent read-only review after implementation is allowed only when the
risk justifies its context cost, such as permissions, persistent data,
backward compatibility, or a security-sensitive boundary. Reviewers report
findings; they do not reopen the domain design during implementation.

### Parallel

Before spawning implementation agents, the root writes a Frozen Contract in
the task record or user-facing plan:

```text
Frozen Contract
- Goal and non-goals
- Inputs, outputs, and public behavior
- Shared names, enums, schemas, and error semantics
- Owned files/subsystems for each worker
- Integration order and acceptance commands
```

Only then assign bounded, non-overlapping work. Use explorer for read-only
mapping, worker for an owned implementation surface, tester for independent
verification, researcher for current external facts, and reviewer for a
read-only post-change review when its value exceeds the cost.

The root remains responsible for architecture, conflict resolution,
integration, and final verification. Do not send two implementation agents to
the same files without an explicit sequential hand-off.

## Scope, cost, and verification

- Keep reports concise: conclusions, relevant paths/symbols, commands run,
  evidence, risks, and blockers.
- Do not use a Scout for a task that plainly satisfies `fast`.
- Do not claim that a static check proves browser behavior, a deployment, an
  external provider result, or production acceptance.
- Preserve unrelated working-tree changes. Do not delete a legacy Skill in a
  target project without a separate explicit confirmation.
- Before completion, inspect the final diff and run the highest-value checks
  appropriate to the selected mode. State any verification that could not run.

## Project scope

This Skill is active because it is installed at
`<project>/.agents/skills/jackloom/SKILL.md`. It applies to that project.
Copying it to a global Codex skills directory is a separate, explicit choice
and is not performed by this workflow.
