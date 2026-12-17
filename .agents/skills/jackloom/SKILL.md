---
name: jackloom
description: Use JackLoom for explicit routing requests, meaningful collaboration or high-risk independent review. Skip this skill for ordinary single-agent work. Supports 单体模式, 节省模式, 均衡模式 and 深度模式.
---

# JackLoom 2.3

## Solo by default

Start with zero subagents. The root explores, implements, tests and self-reviews
routine work, including CRUD, SQL queries, bug fixes and coupled UI/API edits.
Do not announce routing, create a plan solely for routing or spawn a Scout
to decide whether ordinary work needs delegation.

Explicit Solo (`Mode: solo`, 单体模式, 不用子智能体) means zero subagents
for the entire task. If independent review is required, disclose the gap
and leave that gate pending. Never describe self-review as independent.

In automatic routing, delegate only for an explicit collaboration request,
required high-risk review, a concrete unresolved diagnostic question after
focused root investigation, or independent work with a clear time or
correctness benefit and a frozen contract. If uncertain, stay solo.
For diagnosis start with one read-only explorer. For risk alone, implement
with the root and request only the independent reviewer. End delegation
when its purpose is met. Respect runtime rules and user restrictions.

## Routine operations in auto

Handle Git status, diff, commit messages, commits, ordinary pushes, docs,
small fixes, startup and existing tests directly. Skip Scouts, routing reports
and extra verification agents. For a commit inspect the intended staged diff.
For a push inspect the outgoing range and destination. Preserve unrelated work.
For read-only questions and message drafting, report relevant concerns directly.
If the task expands, reassess only the new work.

Start a Reviewer only for an explicit independent review request, a project
requirement or a concrete high-risk change still awaiting review. Identify the
specific behavior and affected path or applicable rule first. Git actions,
filenames, keywords, file count, diff size and generic caution alone never
trigger review. Apply required gates even to pre-existing changes in scope.
Explicit Solo still leaves any unmet independent review pending.

Reuse documented, successful independent review when project rules allow.
Compare the reviewed revision or diff with the current scope, behavior and
relevant dependencies. A new commit ID alone does not invalidate evidence.
Self-review, passing tests and unverified claims cannot satisfy this gate.
If evidence is missing or stale, review the uncovered high-risk changes and
affected interactions. Keep unresolved findings open until verified.

## Budget and approvals

Treat budget and execution mode as independent. Read the effective user and project
config and named roles when needed. Balanced is the fallback budget for collaboration only.
A user can request Eco (节省模式), Balanced (均衡模式) or Deep (深度模式)
for one task. Never rewrite persistent settings for a one-task request.

| Budget | Concurrent children | Support | Worker | Root / independent review |
| --- | --- | --- | --- | --- |
| Eco | 2 | Luna 6 | Luna 6 | Astra 6.3 medium / high |
| Balanced | 3 | Luna 6 | Sol 6.2 | Astra 6.3 medium / high |
| Deep | 4 | Sol 6.2 | Astra 6.3 high | Astra 6.3 high / xhigh |

Support means explorer, researcher and tester. Unmarked efforts are medium.
Use project role defaults unless a permitted override is needed. For one-task
overrides use available model IDs gpt-6-luna, gpt-6.2-sol, gpt-6.3-astra.
Respect runtime limits, model availability and fixed role settings. Never claim
to switch an active root. If a requested model cannot be selected, disclose
the limitation and retain the required permissions. Use the lower of the
budget and runtime concurrency limits. Zero children is normal.

Before writing, read applicable project instructions and inspect Git status
when inside a repository. Honor each project's own approval stages. Only in
projects that require this Spec workflow, enforce
SPECIFY -> PLAN -> TASKS -> IMPLEMENT and the required confirmations.
Never impose a different project's business rules or approval process.

## Invocation and modes

Invoke the skill with `$jackloom`. The user may add one directive near the
start of the request:

```text
Mode: auto | solo | analyze | fast | vertical | parallel
```

If no directive is supplied, `auto` starts in Solo. A budget alone never triggers delegation.

| Mode | Use it when | Agent behavior |
| --- | --- | --- |
| `solo` | User explicitly requests one agent. | Root only, including all checks. |
| `fast` | The requested change is small, its path is known, and it has one clear behavior. | Root works directly. Do not create agents for ceremony. |
| `vertical` | Business decisions, data shape, validation, API behavior, and tests form one dependent chain. | One root owns the chain end to end. |
| `parallel` | At least two workstreams are independent and their shared contract is frozen. | Root defines the contract, then delegates bounded ownership. |
| `analyze` | The user asks for evidence before choosing an execution mode. | Root prepares the Routing Card directly unless an independent Scout was requested. |
| `auto` | The task has no explicit mode. | Apply the Solo gate above before any delegation. |

`analyze` is a decision phase, not an implementation mode. After its Routing
Card is returned, state the proposed mode. Stop for analysis-only requests.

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

For `auto`, select the smallest suitable mode directly when clear.
Investigate coupling directly. Use vertical
when a contract is incomplete. Never manufacture parallel work.

## Routing Scout

The Routing Scout is a logical role implemented with the existing read-only
`explorer` agent profile. It is not an implementation agent and it does not
own architecture.

Use this optional role only for an explicitly requested independent routing assessment.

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

Keep one implementation owner across the dependent chain. The root makes
domain decisions and implements directly. Hand off the complete bounded
slice only when collaboration was requested and decisions are fixed. Run focused checks before review.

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
read-only post-change review only under the Reviewer rules above.

The root remains responsible for architecture, conflict resolution,
integration, and final verification. Do not send two implementation agents to
the same files without an explicit sequential hand-off.

## Escalation and review

- Prefer fresh, minimal context for new agents. Give the goal, owned paths,
  relevant symbols, decisions and checks. Reuse a relevant agent for follow-up.
  Return concise evidence and redacted failure excerpts. Avoid duplicate scans.
- After a demonstrated reasoning blocker, pass the failed attempt and evidence
  to the next available tier (Luna -> Sol -> Astra high). Outside Deep review, reserve xhigh for
  unresolved critical risks. Retry at most once per tier with new evidence.
  Missing permissions, credentials or product decisions require resolution,
  not more model calls. Preserve read-only constraints at every tier.
- Compare changed paths against the baseline and ownership contract. Stop on
  conflicts. Ordinary changes get focused tests and self-review. Routine cross-module
  work stays solo. Schema migrations, destructive data changes, permission
  changes, payments, production configuration, security-sensitive behavior
  and major architecture changes require independent read-only Astra review.
  Read-only investigation and routine queries do not trigger this gate.
  Provide the diff, affected callers, acceptance checks and residual risks.
- Fix material findings with the owner, rerun affected tests and request a
  targeted re-review for an existing independent review. After two unresolved rounds, report the blocker. If
  required review is unavailable, explicitly mark review incomplete.
- Finish with VERIFY. Confirm actual results, untested boundaries and
  remaining risks. Report measured token usage only when requested or useful,
  using local session records. Shared allowance changes are estimates.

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

## Installation scope

A user installation serves projects under this account. A project installation
travels with a repository. Follow applicable local instructions and overrides.
Change installation scope only on explicit request.
