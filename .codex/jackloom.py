"""Switch JackLoom project models without touching permissions or global config."""
import argparse
import json
import os
from pathlib import Path
import re
import tomllib

ASTRA, SOL, LUNA = "gpt-6.3-astra", "gpt-6.2-sol", "gpt-6-luna"
# root effort, concurrent children, support model, worker model, reviewer effort
PRESETS = {
    "eco": ("medium", 2, LUNA, LUNA, "high"),
    "balanced": ("medium", 3, LUNA, SOL, "high"),
    "deep": ("high", 4, SOL, ASTRA, "xhigh"),
}


def settings(profile):
    effort, limit, support, worker, review = PRESETS[profile]
    yield "config.toml", {
        "model": ASTRA, "model_reasoning_effort": effort,
        "agents.max_concurrent_threads_per_session": limit,
        "agents.default_subagent_model": support,
        "agents.default_subagent_reasoning_effort": "medium",
    }
    for role in ("explorer", "researcher", "tester", "worker", "reviewer"):
        model, level = support, "medium"
        if role == "worker":
            model, level = worker, "high" if worker == ASTRA else "medium"
        elif role == "reviewer":
            model, level = ASTRA, review
        yield f"agents/{role}.toml", {"model": model, "model_reasoning_effort": level}


def render(text, fields):
    # Reject unsupported TOML layouts before writing any file.
    expected = tomllib.loads(text)
    for key, value in fields.items():
        section, _, name = key.rpartition(".")
        table = expected[section] if section else expected
        if name not in table:
            raise ValueError(f"missing {key}")
        table[name] = value
        pattern = rf'(?m)^([ \t]*{name}[ \t]*=[ \t]*)("[^\r\n"]*"|\d+)(?=[ \t]*(?:#.*)?\r?$)'
        text, count = re.subn(pattern, lambda m: m[1] + json.dumps(value), text)
        if count != 1:
            raise ValueError(f"ambiguous or unsupported {key}")
    if tomllib.loads(text) != expected:
        raise ValueError("unexpected TOML change")
    return text


def run(directory, profile, apply=False):
    global_paths = {(Path.home() / ".codex").resolve()}
    if os.environ.get("CODEX_HOME"):
        global_paths.add(Path(os.environ["CODEX_HOME"]).expanduser().resolve())
    if directory.resolve() != directory or directory in global_paths:
        raise ValueError("refusing a linked or global configuration directory")
    changes = {}
    for name, fields in settings(profile):
        path = directory / name
        if path.resolve() != path or not path.is_file():
            raise ValueError(f"expected regular project file: {name}")
        old = path.read_bytes()
        text = old.decode("utf-8")
        config = tomllib.loads(text)
        if name == "config.toml":
            if config["agents"].get("enabled") is not True:
                raise ValueError("agents disabled")
        elif config.get("name") != path.stem:
            raise ValueError(f"role mismatch: {name}")
        new = render(text, fields).encode()
        if old != new:
            changes[path] = old, new
    if not apply:
        return [p.relative_to(directory).as_posix() for p in changes]
    written = []
    try:
        for path, (old, new) in changes.items():
            if path.read_bytes() != old:
                raise ValueError(f"concurrent edit: {path}")
            written.append(path)
            path.write_bytes(new)
    except Exception:
        for path in reversed(written):
            path.write_bytes(changes[path][0])
        raise
    return run(directory, profile)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--check", choices=PRESETS, nargs="?", const="balanced")
    action.add_argument("--apply", choices=PRESETS)
    args = parser.parse_args()
    profile = args.apply or args.check or "balanced"
    try:
        script = Path(__file__).absolute()
        if script.is_symlink():
            raise ValueError("refusing a linked profile script")
        drift = run(script.parent, profile, bool(args.apply))
    except (OSError, ValueError, KeyError) as exc:
        parser.error(str(exc))
    if drift:
        parser.error(f"{profile} mismatch in " + ", ".join(drift))
    print(f"JackLoom {profile} verified. Start a new session after switching.")
