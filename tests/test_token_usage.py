import tempfile
import unittest
import importlib.util
import json
from pathlib import Path


SCRIPT = Path(__file__).parents[1] / "scripts" / "token_usage.py"
spec = importlib.util.spec_from_file_location("token_usage", SCRIPT)
token_usage = importlib.util.module_from_spec(spec)
spec.loader.exec_module(token_usage)


def write_rollout(path, meta, records):
    with path.open("w", encoding="utf-8") as fh:
        fh.write(json.dumps({"timestamp": meta["timestamp"], "type": "session_meta", "payload": meta}) + "\n")
        for record in records:
            fh.write(json.dumps(record) + "\n")


def task_started(timestamp, turn_id):
    return {
        "timestamp": timestamp,
        "type": "event_msg",
        "payload": {"type": "task_started", "turn_id": turn_id},
    }


def usage_record(timestamp, tokens, model="test-model"):
    return {
        "timestamp": timestamp,
        "type": "token_usage_record",
        "payload": {
            "model": model,
            "usage": {"input_tokens": tokens, "total_tokens": tokens},
        },
    }


class TurnUsage(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.directory = Path(temp.name)

    def test_turn_window_includes_child_timestamps_and_excludes_later_records(self):
        tmp_path = self.directory
        root_id = "root-123"
        first_turn = "turn-first-aaa"
        second_turn = "turn-second-bbb"
        root_meta = {"id": root_id, "session_id": root_id, "timestamp": "2026-12-12T00:00:00Z"}
        root_records = [
            task_started("2026-12-12T00:00:01Z", first_turn),
            {"timestamp": "2026-12-12T00:00:02Z", "type": "turn_context", "payload": {"model": "root-model"}},
            usage_record("2026-12-12T00:00:03Z", 10),
            task_started("2026-12-12T00:01:00Z", second_turn),
            usage_record("2026-12-12T00:01:01Z", 99),
        ]
        write_rollout(tmp_path / "root.jsonl", root_meta, root_records)

        child_meta = {
            "id": "child-456",
            "session_id": root_id,
            "timestamp": "2026-12-11T23:59:00Z",
            "source": {"subagent": {"thread_spawn": {"agent_role": "worker"}}},
        }
        child_records = [usage_record("2026-12-12T00:00:30Z", 20), usage_record("2026-12-12T00:01:30Z", 80)]
        write_rollout(tmp_path / "child.jsonl", child_meta, child_records)

        turn_id, window = token_usage.select_turn(tmp_path / "root.jsonl", "turn-first")
        assert turn_id == first_turn
        root = token_usage.analyze_thread(tmp_path / "root.jsonl", root_meta, window)
        child = token_usage.analyze_thread(tmp_path / "child.jsonl", child_meta, window)
        assert root["per_model"]["root-model"]["input_tokens"] == 10
        assert child["per_model"]["test-model"]["input_tokens"] == 20
        assert root["per_model"]["root-model"]["total_tokens"] == 10


    def test_per_turn_does_not_fallback_to_cumulative_total(self):
        tmp_path = self.directory
        meta = {"id": "root", "session_id": "root", "timestamp": "2026-12-12T00:00:00Z"}
        records = [
            task_started("2026-12-12T00:00:01Z", "turn-a"),
            {
                "timestamp": "2026-12-12T00:00:02Z",
                "type": "event_msg",
                "payload": {"type": "token_count", "info": {"total_token_usage": {"total_tokens": 500}}},
            },
        ]
        path = tmp_path / "root.jsonl"
        write_rollout(path, meta, records)
        _, window = token_usage.select_turn(path, "latest")
        result = token_usage.analyze_thread(path, meta, window)
        assert result["per_model"] == {}
