"""Manage JackLoom for the current user. Python 3.11+, standard library only."""
import argparse
import contextlib
import stat
import sys
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import tempfile
import tomllib
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]
VERSION = "2.3.0"
SKILL = Path(".agents/skills/jackloom/SKILL.md")
ROLES = ("explorer", "worker", "tester", "researcher", "reviewer")


def read(path):
    if path.resolve() != path or path.is_symlink():
        raise ValueError(f"linked path refused: {path}")
    if not path.exists():
        return None
    if not path.is_file() or path.stat().st_nlink != 1:
        raise ValueError(f"expected a regular unlinked file: {path}")
    return path.read_bytes()


def parse(data):
    return tomllib.loads((data or b"").decode("utf-8-sig"))


def digest(data):
    return hashlib.sha256(data).hexdigest() if data is not None else None


def require_private_dirs(version):
    # Earlier Windows patch levels ignore mode 0700 on new directories.
    minimum = {(3, 11): 10, (3, 12): 4}.get(version[:2], 0)
    if version[2] < minimum:
        raise ValueError("Windows writes require Python 3.11.10+, 3.12.4+ or 3.13+")


@contextlib.contextmanager
def installation_lock(home):
    # Independent CODEX_HOME values still share the user's skill file.
    if os.name == "nt":
        require_private_dirs(sys.version_info)
    path = home / ".jackloom.lock"
    read(path)
    fd = os.open(path, os.O_RDWR | os.O_CREAT, 0o600)
    try:
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield
    finally:
        os.close(fd)


def atomic(path, data):
    if data is None:
        path.unlink()
        return
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    # Private same-volume staging keeps contents hidden until replacement.
    with tempfile.TemporaryDirectory(dir=path.parent) as folder:
        tmp = Path(folder) / "data"
        with os.fdopen(os.open(tmp, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), "wb") as file:
            file.write(data)
            file.flush()
            os.fsync(file.fileno())
        if path.exists():
            if os.name == "nt":
                import ctypes
                # ReplaceFile retains the target DACL. Never ignore ACL merge errors.
                if not ctypes.windll.kernel32.ReplaceFileW(str(path), str(tmp), None, 0, None, None):
                    raise ctypes.WinError()
                return
            tmp.chmod(stat.S_IMODE(path.stat().st_mode))
        os.replace(tmp, path)


def apply(paths, before, after):
    done = []
    try:
        for key, path in paths.items():
            if read(path) != before[key]:
                raise ValueError(f"concurrent edit: {key}")
            if before[key] != after[key]:
                atomic(path, after[key])
                done.append(key)
    except Exception:
        for key in reversed(done):
            if read(paths[key]) == after[key]:
                atomic(paths[key], before[key])
        raise


def merge_config(data, defaults, disabled):
    raw = data or b""
    prefix = b"\xef\xbb\xbf" if raw.startswith(b"\xef\xbb\xbf") else b""
    text = raw[len(prefix):].decode()
    expected = parse(raw)
    fragments = []

    def insert(pos, body):
        nonlocal text
        block = "\n# >>> JackLoom\n" + body + "\n# <<< JackLoom\n"
        if "\r\n" in text:
            block = block.replace("\n", "\r\n")
        text = text[:pos] + block + text[pos:]
        fragments.append(block)

    if "# >>> JackLoom" in text:
        raise ValueError("unmanaged JackLoom config block")
    for section in ("", "agents"):
        table = expected.setdefault(section, {}) if section else expected
        values = defaults["agents"] if section else {k: defaults[k] for k in ("model", "model_reasoning_effort")}
        lines = []
        for key, value in values.items():
            if key in table or (key == "max_threads" and "max_concurrent_threads_per_session" in table):
                continue
            table[key] = value
            lines.append(f"{key} = {json.dumps(value)}")
        if not lines:
            continue
        pos = 0
        if section:
            header = re.search(r"(?m)^[ \t]*\[agents\][ \t]*(?:#[^\r\n]*)?\r?$", text)
            if header:
                pos = header.end() - int(header.group().endswith("\r"))
            else:
                pos = len(text)
                lines.insert(0, "[agents]")
        insert(pos, "\n".join(lines))

    entries = []
    for path in disabled:
        rules = expected.setdefault("skills", {}).setdefault("config", [])
        existing = [r for r in rules if Path(r.get("path", "")) == path]
        if existing:
            if any(r.get("enabled", True) for r in existing):
                raise ValueError(f"existing enabled skill rule: {path}")
            continue
        rules.append({"path": str(path), "enabled": False})
        entries.append(f"[[skills.config]]\npath = {json.dumps(str(path), ensure_ascii=False)}\nenabled = false")
    if entries:
        insert(len(text), "\n".join(entries))
    if tomllib.loads(text) != expected:
        raise ValueError("unsupported TOML layout, no changes made")
    return prefix + text.encode(), fragments


class Installation:
    def __init__(self, home, codex):
        self.home, self.codex = home, codex
        self.store = codex / "jackloom"
        self.paths = {
            "config": codex / "config.toml",
            "instructions": codex / "AGENTS.md",
            "skill": home / SKILL,
            **{role: codex / "agents" / f"{role}.toml" for role in ROLES},
            "state": self.store / "installation.json",
        }
        self.before = {k: read(p) for k, p in self.paths.items()}
        self.state = json.loads(self.before["state"] or b"{}")

    def backup(self):
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S.%fZ")
        folder = self.store / "backups" / stamp
        if folder.resolve() != folder:
            raise ValueError("linked backup path")
        folder.mkdir(parents=True, mode=0o700)
        manifest = {}
        for key, data in self.before.items():
            manifest[key] = {"path": str(self.paths[key]), "sha256": digest(data)}
            if data is not None:
                atomic(folder / (key + ".bak"), data)
        atomic(folder / "manifest.json", json.dumps(manifest, indent=2).encode())
        print("Backup:", folder)

    def original(self):
        base = self.before.copy()
        if not self.state:
            for key in (*ROLES, "skill", "state"):
                if base[key] is not None:
                    raise ValueError(f"unmanaged file exists: {self.paths[key]}")
            return base
        if self.state["skill_path"] != str(self.paths["skill"]):
            raise ValueError("installation belongs to a different user home")
        for key in (*ROLES, "skill"):
            if digest(base[key]) != self.state["hashes"][key]:
                raise ValueError(f"managed file modified or missing: {key}")
            base[key] = None
        for key in ("config", "instructions"):
            data = base[key] or b""
            for block in reversed(self.state["blocks"][key]):
                if data.count(block.encode()) != 1:
                    raise ValueError(f"managed block modified or missing: {key}")
                data = data.replace(block.encode(), b"", 1)
            base[key] = data if data or self.state["existed"][key] else None
        # Removal must not silently re-parent keys added after a managed table.
        current = parse(self.before["config"])
        restored = parse(base["config"])
        for block in self.state["blocks"]["config"]:
            managed = tomllib.loads(block)
            if "skills" in managed:
                for rule in managed["skills"]["config"]:
                    current["skills"]["config"].remove(rule)
                if not current["skills"]["config"] and "config" not in restored.get("skills", {}):
                    del current["skills"]["config"]
                if not current["skills"] and "skills" not in restored:
                    del current["skills"]
            elif "agents" in managed:
                for name in managed["agents"]:
                    del current["agents"][name]
                if not current["agents"] and "agents" not in restored:
                    del current["agents"]
            else:
                section = current["agents"] if "max_threads" in managed else current
                for name in managed:
                    del section[name]
        if current != restored:
            raise ValueError("removing managed blocks would change user TOML semantics")
        base["state"] = None
        return base

    def plan(self, action, projects):
        if action != "install" and not self.state:
            raise ValueError("JackLoom is not installed")
        base = self.original()
        if action == "uninstall":
            return base
        if (read(self.codex / "AGENTS.override.md") or b"").strip():
            raise ValueError("AGENTS.override.md shadows personal instructions")
        disabled = set(map(Path, self.state.get("disabled", [])))
        for project in projects:
            path = project.resolve() / SKILL
            if path == self.paths["skill"] or not path.is_file():
                raise ValueError(f"expected a project JackLoom skill: {path}")
            disabled.add(path)
        out = base.copy()
        presets = runpy.run_path(str(ROOT / ".codex/jackloom.py"))
        fields = dict(presets["settings"]("balanced"))
        # CLI 0.142 interprets newer [agents] keys as role definitions.
        # Both clients support max_threads and standalone named profiles.
        root = fields["config.toml"]
        defaults = {
            "model": root["model"],
            "model_reasoning_effort": root["model_reasoning_effort"],
            "agents": {"max_threads": root["agents.max_threads"]},
        }
        out["config"], blocks = merge_config(base["config"], defaults, sorted(disabled))
        config = parse(out["config"])
        if config["agents"].get("enabled") is False or config.get("features", {}).get("multi_agent") is False:
            raise ValueError("agents explicitly disabled in existing config")
        if any(key in config["agents"] for key in ROLES):
            raise ValueError("existing role in [agents] conflicts with JackLoom")
        for rule in config.get("skills", {}).get("config", []):
            if Path(rule.get("path", "")) == self.paths["skill"] and not rule.get("enabled", True):
                raise ValueError("user skill disabled by existing config")
        prior = base["instructions"] or b""
        if b"<!-- JackLoom" in prior:
            raise ValueError("unmanaged JackLoom instructions")
        block = "\n\n<!-- JackLoom begin -->\n" + (ROOT / "AGENTS.md").read_text(encoding="utf8").split("\n", 1)[1].strip() + "\n<!-- JackLoom end -->\n"
        out["instructions"] = prior + block.encode()
        out["skill"] = (ROOT / SKILL).read_bytes()
        for role in ROLES:
            name = f"agents/{role}.toml"
            text = (ROOT / ".codex" / name).read_text(encoding="utf8")
            out[role] = presets["render"](text, fields[name]).encode()
        state = {
            "version": VERSION, "skill_path": str(self.paths["skill"]),
            "disabled": sorted(map(str, disabled)),
            "blocks": {"config": blocks, "instructions": [block]},
            "existed": {k: base[k] is not None for k in ("config", "instructions")},
            "hashes": {k: digest(out[k]) for k in (*ROLES, "skill")},
        }
        out["state"] = json.dumps(state, indent=2).encode()
        return out

    def change(self, action, projects=(), dry=False):
        out = self.plan(action, projects)
        changed = [k for k in out if out[k] != self.before[k]]
        print("Changes:", ", ".join(changed) or "none")
        if changed and not dry:
            self.backup()
            apply(self.paths, self.before, out)
            print("Done. Start a new Codex session.")

    def doctor(self, projects):
        config = parse(self.before["config"])
        print("Installed:", self.state.get("version", "no"), "| source:", VERSION)
        ok = True
        try:
            if self.plan("install", ()) != self.before:
                print("Installation or update needed")
                ok = False
        except ValueError as error:
            print("Conflict:", error)
            ok = False
        agents = config.get("agents", {})
        models = {config.get("model"), agents.get("default_subagent_model")}
        print("Root:", config.get("model"), config.get("model_reasoning_effort"))
        print("Child limit:", agents.get("max_concurrent_threads_per_session", agents.get("max_threads")))
        for role in ROLES:
            if self.before[role]:
                info = parse(self.before[role])
                print(role, info.get("model"), info.get("model_reasoning_effort"))
                models.add(info.get("model"))
        cache = self.codex / "models_cache.json"
        if cache.is_file():
            available = {m["slug"] for m in json.loads(cache.read_bytes())["models"]}
            missing = (models - {None}) - available
            if missing:
                print("Absent from model cache:", sorted(missing))
                ok = False
        else:
            print("No local model catalog. Model access unverified.")
        ignored = {Path(r["path"]) for r in config.get("skills", {}).get("config", [])
                   if r.get("path") and r.get("enabled") is False}
        roots = set(projects) | {Path(name) for name in config.get("projects", {}) if Path(name).is_absolute()}
        for folder in sorted(roots):
            for name in (SKILL, Path(".agents/skills/astra-orchestrator/SKILL.md")):
                path = folder / name
                if path.is_file() and path != self.paths["skill"]:
                    if path in ignored:
                        print("Local skill disabled:", path)
                    else:
                        print("Potential duplicate:", path)
                        ok = False
            cfg = folder / ".codex/config.toml"
            if cfg.is_file():
                print("Project config:", folder)
                local = parse(read(cfg))
                for key in ("model", "model_reasoning_effort", "agents"):
                    if key in local and key != "agents" and local[key] != config.get(key):
                        print("  Local override:", key)
                local_agents = local.get("agents", {})
                cap = local_agents.get("max_concurrent_threads_per_session", local_agents.get("max_threads"))
                if cap and cap != agents.get("max_concurrent_threads_per_session", agents.get("max_threads")):
                    print("  Local child limit:", cap)
                if local_agents.get("enabled") is False:
                    print("  Agents disabled locally")
            for role in ROLES:
                path = folder / ".codex/agents" / (role + ".toml")
                if path.is_file() and parse(read(path)) != parse(self.before[role]):
                    print("  Local role override:", path)
        return ok


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("install", "update", "backup", "uninstall", "doctor"))
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--prefer-global", type=Path, action="append", default=[], metavar="PROJECT")
    parser.add_argument("--project", type=Path, action="append", default=[], help="Additional doctor scan")
    args = parser.parse_args()
    if args.prefer_global and args.action not in ("install", "update"):
        parser.error("--prefer-global requires install or update")
    if args.project and args.action != "doctor":
        parser.error("--project requires doctor")
    if args.dry_run and args.action in ("doctor", "backup"):
        parser.error("--dry-run is for install, update or uninstall")
    home = Path.home().absolute()
    codex = Path(os.environ.get("CODEX_HOME") or home / ".codex").expanduser().absolute()
    try:
        if codex == ROOT / ".codex" or home == ROOT:
            raise ValueError("refusing to modify the source checkout")
        readonly = args.dry_run or args.action == "doctor"
        with contextlib.nullcontext() if readonly else installation_lock(home):
            target = Installation(home, codex)
            if args.action == "doctor":
                return 0 if target.doctor([p.resolve() for p in args.project]) else 1
            if args.action == "backup":
                target.backup()
            else:
                target.change(args.action, args.prefer_global, args.dry_run)
    except (ValueError, OSError, KeyError, TypeError) as exc:
        parser.error(str(exc))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
