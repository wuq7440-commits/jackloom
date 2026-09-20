# Plus Plan

Choose this preset if you are on a Plus plan and want GPT-5.6 Terra to run
the root orchestration at high reasoning.

The installers (`setup.sh`, `setup.ps1`) ask for your plan and install this
variant automatically when you select `Plus`; the full file is
`.codex/config.plus.toml`. For a manual or global setup, add or merge this
into:

`~/.codex/config.toml`

```toml
# Root
model = "gpt-5.6-terra"
model_reasoning_effort = "high"
```

Subagents keep their pinned models from `.codex/agents/*.toml`. Explorer,
worker, tester, and researcher run on Luna. The reviewer stays on GPT-5.6 Terra
on the Plus plan too: it is a single, read-only, `high`-effort thread, and it
gives you an independent review of the change. If you want every role to use
Terra, change the execution-role `model` fields in `.codex/agents/*.toml` as well.

See `token-usage.md` for how to measure the difference on your own tasks.
