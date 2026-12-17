import contextlib
import io
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

from scripts import jackloom_global as jl


class GlobalInstall(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve()
        self.codex = self.home / "custom-codex"
        self.codex.mkdir()
        self.config = self.codex / "config.toml"
        self.notes = self.codex / "AGENTS.md"
        self.enterContext(contextlib.redirect_stdout(io.StringIO()))

    def target(self):
        return jl.Installation(self.home, self.codex)

    def test_roundtrip_and_backup(self):
        self.config.write_bytes(b'\xef\xbb\xbfmodel = "personal"\r\n[plugins.example]\r\nenabled = true\r\n')
        self.notes.write_bytes("个性设置".encode())
        before = self.target().before
        self.target().change("install", dry=True)
        self.assertEqual(before, self.target().before)
        self.target().change("install")
        target = self.target()
        self.assertTrue(target.doctor([]))
        self.assertEqual(jl.parse(target.before["config"])["model"], "personal")
        self.assertTrue(jl.parse(target.before["config"])["plugins"]["example"]["enabled"])
        self.assertEqual(target.before, target.plan("install", []))
        target.change("update")
        backups = list((target.store / "backups").iterdir())
        self.assertEqual(len(backups), 1)
        self.assertEqual((backups[0] / "config.bak").read_bytes(), before["config"])
        self.notes.write_bytes(self.notes.read_bytes() + b"\nnew note")
        self.config.write_bytes(self.config.read_bytes() + b"\n[new]\na=1\n")
        self.target().change("uninstall")
        before["config"] += b"\n[new]\na=1\n"
        before["instructions"] += b"\nnew note"
        self.assertEqual(before, self.target().before)

    def test_upgrade_routing_from_22(self):
        old = self.home / "previous"
        shutil.copytree(jl.ROOT / ".codex", old / ".codex")
        (old / jl.SKILL).parent.mkdir(parents=True)
        (old / jl.SKILL).write_text("# JackLoom 2.2")
        (old / "AGENTS.md").write_text("# Project\nStart with zero subagents.")
        self.notes.write_bytes(b"Local approval rules")
        with patch.object(jl, "ROOT", old), patch.object(jl, "VERSION", "2.2.0"):
            self.target().change("install")
        previous = self.target().before
        self.target().change("update")
        current = self.target()
        self.assertEqual(current.state["version"], "2.3.0")
        self.assertEqual({k for k in previous if previous[k] != current.before[k]},
                         {"instructions", "skill", "state"})
        for key in ("instructions", "skill"):
            policy = " ".join(current.before[key].decode().split())
            self.assertIn("Git status, diff, commit messages, commits, ordinary pushes", policy)
            self.assertIn("Start a Reviewer only for an explicit independent review request", policy)
            self.assertIn("concrete high-risk change still awaiting review", policy)
            self.assertIn("Reuse documented, successful independent review", policy)
        self.assertIn(b"require independent read-only Astra review", current.before["skill"])
        self.assertEqual(current.plan("update", []), current.before)
        current.change("uninstall")
        self.assertEqual(self.notes.read_bytes(), b"Local approval rules")

    def test_preserve_agent_keys(self):
        self.config.write_bytes(b"[agents] # existing\r\nmax_threads=1\r\n")
        before = self.target().before
        self.target().change("install")
        agents = jl.parse(self.config.read_bytes())["agents"]
        self.assertEqual(agents["max_threads"], 1)
        self.assertNotIn("max_concurrent_threads_per_session", agents)
        self.target().change("uninstall")
        self.assertEqual(before, self.target().before)

    def test_duplicate_project(self):
        path = self.home / "project" / jl.SKILL
        path.parent.mkdir(parents=True)
        path.write_bytes(b"local")
        folder = self.home / "project"
        self.target().change("install")
        self.assertFalse(self.target().doctor([folder]))
        self.target().change("update", [folder])
        self.assertTrue(self.target().doctor([folder]))
        self.assertEqual(self.target().plan("update", []), self.target().before)
        self.target().change("uninstall")
        self.assertEqual(path.read_bytes(), b"local")
        self.assertFalse(self.config.exists())

    def test_conflict(self):
        self.config.write_bytes(b"[agents]\nenabled=false")
        with self.assertRaises(ValueError):
            self.target().change("install")
        self.config.write_bytes(b"")
        self.notes.write_bytes(b"personal")
        (self.codex / "agents").mkdir()
        (self.codex / "agents/worker.toml").write_bytes(b"local")
        with self.assertRaises(ValueError):
            self.target().change("install")
        self.assertEqual(self.notes.read_bytes(), b"personal")

    def test_modified_role(self):
        self.target().change("install")
        self.target().paths["tester"].write_bytes(b"custom")
        before = self.target().before
        for action in ("update", "uninstall"):
            with self.assertRaises(ValueError):
                self.target().change(action)
            self.assertEqual(before, self.target().before)

    def test_rollback(self):
        original = jl.atomic
        before = self.target().before

        def fail(path, data):
            if path.name == "worker.toml":
                raise OSError("interrupted")
            original(path, data)

        with patch.object(jl, "atomic", fail), self.assertRaises(OSError):
            self.target().change("install")
        self.assertEqual(self.target().before, before)

    def test_concurrent_change(self):
        target = self.target()
        self.notes.write_bytes(b"concurrent")
        with self.assertRaises(ValueError):
            target.change("install")
        self.assertEqual(self.notes.read_bytes(), b"concurrent")
        self.assertFalse(self.config.exists())

    def test_managed_table_extension_cannot_move_keys(self):
        for suffix in (b"\nmax_depth=2\n", b"\n# comment\nother = 1\n"):
            with self.subTest(suffix=suffix):
                self.config.write_bytes(b"[plugins.example]\nenabled=true\n")
                self.target().change("install")
                original = self.config.read_bytes()
                self.config.write_bytes(original + suffix)
                before = self.target().before
                for action in ("update", "uninstall"):
                    with self.assertRaises(ValueError):
                        self.target().change(action)
                self.assertEqual(before, self.target().before)
                self.config.write_bytes(original)
                self.target().change("uninstall")

    def test_disabled_skill_extension(self):
        folder = self.home / "local"
        skill = folder / jl.SKILL
        skill.parent.mkdir(parents=True)
        skill.write_bytes(b"local")
        self.target().change("install", [folder])
        self.config.write_bytes(self.config.read_bytes() + b"\ncustom=1\n")
        with self.assertRaises(ValueError):
            self.target().change("uninstall")

    def test_lock_excludes_second_process(self):
        import subprocess
        import sys
        code = ("from scripts.jackloom_global import installation_lock, Path; "
                "import sys; guard=installation_lock(Path(sys.argv[1])); guard.__enter__()")
        with jl.installation_lock(self.home):
            result = subprocess.run([sys.executable, "-B", "-c", code, str(self.home)],
                                    cwd=jl.ROOT, capture_output=True)
            self.assertNotEqual(result.returncode, 0)
        with jl.installation_lock(self.home):
            pass

    def test_legacy_config_compatibility(self):
        self.target().change("install")
        self.assertEqual(jl.parse(self.config.read_bytes())["agents"], {"max_threads": 3})

    def test_windows_private_directory_versions(self):
        for version in [(3, 11, 9), (3, 12, 3)]:
            with self.assertRaises(ValueError):
                jl.require_private_dirs(version)
        for version in [(3, 11, 10), (3, 12, 4), (3, 13, 0)]:
            jl.require_private_dirs(version)
