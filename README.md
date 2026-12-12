# JackLoom 2.1

JackLoom gives Codex a project-level policy for deciding when to delegate.
GPT-6.3 Astra handles routine development, testing and self-review on its own.
You can work across several files or a full UI/API change without starting
another agent.

**中文速览** · 默认由主控独立完成日常开发。明确要求全程单体时，在提示中写
`Mode: solo`。需要协作时，默认的 Balanced 档最多允许 3 个子智能体并发。
已有项目升级前请保留自己的 `AGENTS.md`，检查安装器列出的覆盖范围。

[Install](#project-setup) · [Choose a mode](#using-the-skill) · [Switch profiles](#project-profiles) · [Measure usage](#measure-usage)

## What's new in 2.1

- **Solo by default.** The root investigates first. Automatic routing can add
  an explorer for a specific blocker or split independent work once the
  shared contract and file ownership are clear.
- **Independent review for high-risk changes.** Database migrations, destructive
  data changes, permissions, payments, production configuration, security and
  major architecture changes require a separate review. Project approval
  stages still apply.
- **Three collaboration budgets.** Eco, Balanced and Deep set model choices
  and concurrency ceilings. A budget never triggers delegation by itself.
- **Per-turn reports.** Inspect one request and its child activity in a long
  session using local Codex logs.

## Project setup

Use Python 3.11+ (`python` on Windows, `python3` or `python` on POSIX).
Check that your Codex environment offers the models in the selected profile.
Use `python3` in the commands below if your system requires it.

```bash
git clone https://github.com/wuq7440-commits/jackloom.git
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

Both plan choices install Balanced. The Plus template remains for
compatibility with existing installer prompts. Verify the installed profile
before starting a session. Keep your own AGENTS.md if it contains business
rules and merge the Solo and review instructions from this repository.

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


### Upgrade an existing project

Installed files are local copies. Updating this repository leaves existing
projects unchanged until you rerun the installer. Review your target diff
first, then update the JackLoom checkout and rerun the installer above.
If the project has custom instructions, skip the `AGENTS.md` overwrite
and merge [the routing rules](AGENTS.md) manually. Review local permission
settings before accepting a `.codex` overwrite.

From the target project, verify the fresh Balanced installation and inspect
the changes before opening a new Codex session.

```sh
python .codex/jackloom.py --check balanced
git status --short
git diff -- .codex .agents AGENTS.md
```

## Using the skill

Write ordinary requests as usual. To choose a mode explicitly, start a
prompt with `$jackloom` and a mode directive.

| Mode | What Codex does |
| --- | --- |
| `auto` (default) | Starts alone and delegates only when a routing condition applies. |
| `solo` | Keeps the entire task on the root. Reports any required independent review as pending. |
| `analyze` | Assesses the work and recommends an approach. Ask for analysis only to stop before implementation. |
| `fast` | Makes a known, low-risk change and runs focused checks directly. |
| `vertical` | Keeps a coupled change with one implementation owner. |
| `parallel` | Splits independent work after documenting shared behavior, ownership and verification. |

```text
$jackloom
Mode: solo
Trace the login failure and run the smallest relevant regression test.
```

These are instructions for Codex. The project keeps agent tools available
for tasks that need them. See [routing examples](guides/jackloom-routing.md).

## Project profiles

The installer selects **Balanced**. The configured model IDs are
`gpt-6.3-astra`, `gpt-6.2-sol` and `gpt-6-luna`. Limits count concurrent
children and exclude the root.

| Profile | Root | Explorer, tester, researcher | Worker | Reviewer | Max children |
| --- | --- | --- | --- | --- | --- |
| eco | Astra medium | Luna medium | Luna medium | Astra high | 2 |
| balanced | Astra medium | Luna medium | Sol medium | Astra high | 3 |
| deep | Astra high | Sol medium | Astra high | Astra xhigh | 4 |

Run from an installed project with Python 3.11+. The switcher validates
all six TOML files before writing. It updates tracked project files, so
review the diff before sharing it. It leaves permissions and global settings
alone. Start a new session after a persistent switch.

```sh
python .codex/jackloom.py --apply eco
python .codex/jackloom.py --check eco
```

To switch again, replace `eco` with `deep` or `balanced`. Restore the
installer defaults with the following command.

```sh
python .codex/jackloom.py --apply balanced
```

For one task, ask for Eco, Balanced or Deep in the prompt. This guides
delegation within available roles and limits. The running root model is fixed.
Both installers normalize the staged copy to Balanced before installing.

## Measure usage

Run these commands in the JackLoom checkout. List sessions first, then
replace `ROOT_ID` with the reported ID of the session you want to inspect.

```sh
python scripts/token_usage.py --list
python scripts/token_usage.py --root ROOT_ID --turn latest
python scripts/token_usage.py --root ROOT_ID --format json
```

Turn reports use timestamped response records, including child responses
in the same time window. Older logs may lack these records. Account-wide
allowance changes can include unrelated activity. See the
[measurement guide](guides/token-usage.md) before estimating savings.

## Verify the source checkout

Run the Python suite and static checks, then the installer test for your
platform. The PowerShell installer test uses Windows PowerShell.

```sh
python -B -m unittest discover -s tests
pwsh -File tests/verify-jackloom.ps1
pwsh -File tests/verify-jackloom-installer.ps1
sh tests/verify-jackloom-installer.sh
```

## Upstream attribution

JackLoom is a derivative work that was inspired by
[donvito/codex-astra-luna-orchestrator](https://github.com/donvito/codex-astra-luna-orchestrator).
It keeps the upstream Apache License 2.0 and adds the JackLoom routing model,
documentation, installers, and verification scripts. The upstream project and
its contributors do not endorse this derivative.

## License

Licensed under the [Apache License 2.0](LICENSE). See [NOTICE](NOTICE) for
upstream attribution.
