# JackLoom — Adaptive Agent Workflow

A configurable Codex setup where GPT-5.6 Terra is the root/orchestrator and reviewer, while GPT-5.6 Luna is the default and pinned model for execution subagents.

The installer asks which Codex plan you are on. Both plans install GPT-5.6 Terra at high reasoning. Subagent roles are identical on both plans, except the reviewer is pinned to GPT-5.6 Terra.

## Upstream attribution

JackLoom is a derivative work that was inspired by
[donvito/codex-astra-luna-orchestrator](https://github.com/donvito/codex-astra-luna-orchestrator).
It keeps the upstream Apache License 2.0 and adds the JackLoom routing model,
documentation, installers, and verification scripts. The upstream project and
its contributors do not endorse this derivative.

## Layout

```text
.
├── .codex/
│   ├── config.toml         (Pro: Terra root)
│   ├── config.plus.toml    (Plus: Terra high root; installed as config.toml)
│   └── agents/
│       ├── explorer.toml
│       ├── worker.toml
│       ├── tester.toml
│       ├── reviewer.toml
│       └── researcher.toml
├── .agents/
│   └── skills/
│       └── jackloom/
│           └── SKILL.md
├── guides/
│   ├── fast-iteration.md
│   ├── complex-repo-work.md
│   ├── routine-coding.md
│   ├── full-orchestration.md
│   ├── plus-plan.md
│   ├── token-usage.md
│   └── jackloom-routing.md
├── scripts/
│   └── token_usage.py
├── AGENTS.md
├── NOTICE
├── setup.sh
├── setup.ps1
└── LICENSE
```

## Main configuration knobs

Edit `.codex/config.toml`:

```toml
model = "gpt-5.6-terra"
model_reasoning_effort = "high"

[agents]
enabled = true
max_concurrent_threads_per_session = 4
default_subagent_model = "gpt-5.6-luna"
default_subagent_reasoning_effort = "medium"
```

`.codex/config.plus.toml` uses a Terra root at high reasoning:

```toml
model = "gpt-5.6-terra"
model_reasoning_effort = "high"
```

The installer writes whichever one matches your plan to `.codex/config.toml`
in the target repository; `config.plus.toml` itself is never installed.

Each role file is explicitly pinned to its intended model: Luna for explorer, worker, tester, and researcher; Terra for reviewer. This means changing only `default_subagent_model` will affect generic spawned agents, but not the named roles.

If you want one knob to control all subagents, remove the `model` and `model_reasoning_effort` overrides from each `.codex/agents/*.toml` file.

Then the named roles inherit the `[agents]` defaults.

## Project setup

Clone this repository:

```bash
git clone https://github.com/WQJ-JS/jackloom.git
cd jackloom
```

The target project must already exist and must be different from this setup
repository.

### macOS and Linux

Run the shell installer:

```bash
./setup.sh
```

### Windows

Run the PowerShell installer from Windows PowerShell:

```powershell
powershell -ExecutionPolicy Bypass -File .\setup.ps1
```

With PowerShell 7, you can use:

```powershell
pwsh -File .\setup.ps1
```

### Installer prompts

When asked for the target repository, enter its absolute or relative path. For
example:

```text
Target repository path: ../my-project
```

Next, choose your Codex plan:

```text
Codex plan:
  1) Pro  - GPT-5.6 Terra orchestrates, GPT-5.6 Luna executes, GPT-5.6 Terra reviews
  2) Plus - GPT-5.6 Terra (high reasoning) orchestrates, GPT-5.6 Luna executes, GPT-5.6 Terra reviews
Select plan [1/2] (default 1):
```

This only affects which root configuration is written to `.codex/config.toml`.
Agent role files are the same on both plans: explorer, worker, tester, and
researcher run on Luna; the reviewer runs on Terra on Plus as well.

The installer then asks whether to install each component:

- `.codex` contains the root configuration and agent role profiles.
- `.agents` contains the project-scoped `jackloom` skill.
- `AGENTS.md` gives Codex the project-level orchestration instructions.

Press Enter or answer `y` to install a component; answer `n` to skip it. All
three components are selected by default.

If a component already exists, the installer lists the exact paths that would
be overwritten and asks again before making changes:

```text
WARNING: the following existing files will be overwritten:
  - .codex/config.toml
Update .codex? New files will be added; only paths listed above will be replaced. [y/N]
```

Existing-file updates default to `n`. If approved, missing files are added and
only the listed paths are replaced. Other files already present in the target
component remain untouched.

After setup, launch Codex from the target repository. Project-scoped `.codex`
configuration and `.agents/skills/jackloom` are loaded only for that project.

If the target already has `.agents/skills/astra-orchestrator`, the installer
keeps it by default after installing JackLoom. It offers a separate opt-in
removal only for a regular directory without symbolic links or junctions.

See `guides/` for copy-paste model presets and the Terra + Luna topology. The
guides are intentionally separate from the installers so you can review and
adapt settings for your Codex version without changing a global config
automatically.

## Personal/global setup

For agents, copy the TOML files to:

```text
~/.codex/agents/
```

For the skill, copy the skill folder to:

```text
~/.agents/skills/jackloom/
```

Merge the settings from `.codex/config.toml` (Pro) or `.codex/config.plus.toml`
(Plus) into your existing:

```text
~/.codex/config.toml
```

Do not blindly overwrite your existing global config if you already have MCP servers, providers, permissions, or other settings.

## Using the skill

Codex may select the skill automatically when the task matches its description.

You can also invoke it explicitly from Codex CLI or the IDE extension with:

```text
$jackloom
```

Example prompt:

```text
$jackloom

Mode: analyze
Assess whether the new invoice export endpoint should use one owner or
parallel work. Do not implement it yet.
```

`Mode: auto` is the default. Use `fast` for a small, known change,
`vertical` for a coupled end-to-end chain, and `parallel` only after the root
has frozen the shared contract. See
[`guides/jackloom-routing.md`](guides/jackloom-routing.md) for the Routing
Scout contract and examples.

## Suggested topology

```text
                 GPT-5.6 Terra
             root / orchestrator
                      |
      +---------------+---------------+
      |               |               |
   explorer          worker         researcher
     Luna             Luna             Luna
      |               |
      +-------+-------+
              |
           tester
            Luna
              |
          reviewer
           Terra
              |
              v
         GPT-5.6 Terra
      integrate + verify
```

## Tuning

For cheaper/faster runs:
- set Terra reasoning to `medium`
- set Luna reasoning to `low` or `medium`
- use 3-4 concurrent threads

For larger codebases:
- keep Terra at `high`
- keep Luna at `medium`
- use 6-8 concurrent threads, only when tasks are actually independent

For strict parent/child separation:
- keep explorer/reviewer/researcher read-only
- keep worker/tester workspace-write
- leave the root in workspace-write so it can integrate changes

## Token usage

Orchestration is not free: the root stays in the loop for the whole task and
every subagent carries its own context. Usage depends on repository size and
task shape, so there is no single number. `scripts/token_usage.py` reads the
rollout logs Codex already writes under `~/.codex/sessions` and reports usage
per thread, role, and model, plus the change in your 5-hour and 7-day rate
limit windows:

```bash
scripts/token_usage.py --list --date 2026-09-07
scripts/token_usage.py --latest --date 2026-09-07
```

See [`guides/token-usage.md`](guides/token-usage.md) for a measurement
protocol, one sample run with real numbers, and tips for reducing usage.

Plus users who choose Terra use the high-reasoning preset; for a
manual or global setup see [`guides/plus-plan.md`](guides/plus-plan.md):

```toml
# Root
model = "gpt-5.6-terra"
model_reasoning_effort = "high"
```

## Important behavior

Explicit model choices during a spawn override `[agents]` defaults. Custom agent files that specify `model` or `model_reasoning_effort` also take precedence over inherited defaults.

The execution role files are pinned to Luna intentionally, while the reviewer is pinned to Terra for independent final review. Terra remains the orchestrator unless you deliberately change the role configuration.

## License

Licensed under the [Apache License 2.0](LICENSE). See [NOTICE](NOTICE) for
upstream attribution.
