# Complex repository work

Keep coupled changes vertical. Freeze shared contracts before parallel work. Require independent review for high-risk changes. File or module count alone never triggers review.

For a single task, request Deep in your prompt. For a persistent
project switch, run these commands in the installed project with Python 3.11+
and start a new session.

```sh
python .codex/jackloom.py --apply deep
python .codex/jackloom.py --check deep
```

See [profile settings](../README.md#project-profiles) and [routing](jackloom-routing.md).
