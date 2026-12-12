# Routine coding

Use Mode: auto. The root handles routine development and tests alone. Use Mode: solo to prohibit all delegation.

For a single task, request Balanced in your prompt. For a persistent
project switch, run these commands in the installed project with Python 3.11+
and start a new session.

```sh
python .codex/jackloom.py --apply balanced
python .codex/jackloom.py --check balanced
```

See [profile settings](../README.md#project-profiles) and [routing](jackloom-routing.md).
