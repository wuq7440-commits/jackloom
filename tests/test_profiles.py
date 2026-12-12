import runpy
import shutil
import tempfile
import tomllib
import unittest
from unittest.mock import patch
from pathlib import Path


SOURCE = Path(__file__).resolve().parents[1] / ".codex"
run = runpy.run_path(str(SOURCE / "jackloom.py"))["run"]


class Profiles(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.directory = shutil.copytree(SOURCE, Path(temp.name).resolve() / ".codex")

    def snapshot(self):
        return {p: p.read_bytes() for p in self.directory.rglob("*.toml")}

    def test_presets(self):
        self.assertEqual(run(self.directory, "balanced"), [])
        config = self.directory / "config.toml"
        self.assertEqual(config.read_bytes(), (SOURCE / "config.plus.toml").read_bytes())
        config.write_bytes(config.read_bytes().replace(b"on-request", b"never"))
        before = self.snapshot()
        for name, cap, worker, review in [
            ("eco", 2, "gpt-6-luna", "high"),
            ("deep", 4, "gpt-6.3-astra", "xhigh"),
            ("balanced", 3, "gpt-6.2-sol", "high"),
        ]:
            self.assertEqual(run(self.directory, name, True), [])
            root = tomllib.loads(config.read_text())
            self.assertEqual(root["model"], "gpt-6.3-astra")
            self.assertEqual(root["approval_policy"], "never")
            self.assertEqual(root["agents"]["max_concurrent_threads_per_session"], cap)
            for path in (self.directory / "agents").glob("*.toml"):
                role = tomllib.loads(path.read_text())
                support = "gpt-6.2-sol" if name == "deep" else "gpt-6-luna"
                expected = {"worker": worker, "reviewer": "gpt-6.3-astra"}.get(path.stem, support)
                self.assertEqual(role["model"], expected)
                if path.stem == "reviewer":
                    self.assertEqual(role["model_reasoning_effort"], review)
                    self.assertEqual(role["sandbox_mode"], "read-only")
        self.assertEqual(before, self.snapshot())

    def test_fail_before_writing(self):
        path = self.directory / "agents/reviewer.toml"
        path.write_bytes(path.read_bytes().replace(b"model =", b"other ="))
        before = self.snapshot()
        with self.assertRaises(ValueError):
            run(self.directory, "deep", True)
        self.assertEqual(before, self.snapshot())

    def test_check_never_writes(self):
        before = self.snapshot()
        self.assertIn("agents/worker.toml", run(self.directory, "eco"))
        self.assertEqual(before, self.snapshot())

    def test_refuse_global(self):
        before = self.snapshot()
        with patch.object(Path, "home", return_value=self.directory.parent):
            with self.assertRaisesRegex(ValueError, "global"):
                run(self.directory, "deep", True)
        self.assertEqual(before, self.snapshot())

    def test_refuse_custom_codex_home(self):
        before = self.snapshot()
        with patch.dict("os.environ", {"CODEX_HOME": str(self.directory)}):
            with self.assertRaisesRegex(ValueError, "global"):
                run(self.directory, "deep", True)
        self.assertEqual(before, self.snapshot())
