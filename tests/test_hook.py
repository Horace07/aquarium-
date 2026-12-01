"""python -m unittest discover tests"""
import json
import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "aquarium"))
import event  # noqa: E402
import hook  # noqa: E402

CFG = {"lang": "en", "project_pattern": r"tickets[/\\]([\w-]+)",
       "rules": [{"match": "psql", "station": "db", "action": "read", "bubble": "I query the DB"},
                 {"match": "(", "station": "broken"}]}  # a bad regex must be skipped, not crash


class Classify(unittest.TestCase):
    def test_project_rule_first(self):
        self.assertEqual(hook.classify("Bash", {"command": "psql -c 'select 1'"}, CFG), ("db", "read", "I query the DB", None))

    def test_builtin_git_and_write_tool(self):
        self.assertEqual(hook.classify("Bash", {"command": "git commit -m x"}, CFG)[:2], ("ship", "write"))
        self.assertEqual(hook.classify("Edit", {"file_path": "tickets/T-12/notes.md"}, CFG), ("docs", "write", "I write a file", "T-12"))

    def test_fallback_and_secret(self):
        self.assertEqual(hook.classify("Grep", {"pattern": "foo"}, CFG)[0], "plan")
        self.assertIsNone(hook.classify("Read", {"file_path": "app/.env"}, CFG))

    def test_mcp_tool_name_is_matched(self):
        cfg = {"rules": [{"match": "mcp__pg__", "station": "db", "bubble": "x"}]}
        self.assertEqual(hook.classify("mcp__pg__query", {"sql": "select"}, cfg)[0], "db")


class Events(unittest.TestCase):
    def test_plan_steps_then_never_logs_the_prompt(self):
        with tempfile.TemporaryDirectory() as d:
            data = pathlib.Path(d)
            pre = {"hook_event_name": "PreToolUse", "tool_name": "TodoWrite",
                   "tool_input": {"todos": [{"content": "a", "status": "completed"}, {"content": "b", "status": "in_progress"}]}}
            self.assertEqual(hook.build_event(pre, CFG, data), {"evt": "Etape", "texte": "b", "n": 2, "total": 2})
            ev = hook.build_event({"hook_event_name": "UserPromptSubmit", "prompt": "my password is x"}, CFG, data)
            self.assertNotIn("password", json.dumps(ev))

    def test_subagents(self):
        with tempfile.TemporaryDirectory() as d:
            data = pathlib.Path(d)
            start = hook.build_event({"hook_event_name": "SubagentStart", "agent_id": "agent-1", "agent_type": "Explore"}, CFG, data)
            self.assertEqual(start, {"evt": "SubagentStart", "type": "Explore", "agent": "agent-1"})
            pre = hook.build_event({"hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {"command": "psql"}, "agent_id": "agent-1"}, CFG, data)
            self.assertEqual((pre["pole"], pre["agent"]), ("db", "agent-1"))
            main = hook.build_event({"hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {"command": "psql"}}, CFG, data)
            self.assertNotIn("agent", main)

    def test_stale_office(self):
        with tempfile.TemporaryDirectory() as d:
            root = pathlib.Path(d)
            (root / ".aquarium").mkdir()
            (root / "CLAUDE.md").write_text("v1", encoding="utf-8")
            scene = root / ".aquarium" / "scene.json"
            scene.write_text(json.dumps({"version": 2, "fingerprint": hook.fingerprint(root)}), encoding="utf-8")
            self.assertIsNone(hook.stale(root, "en"))
            (root / "CLAUDE.md").write_text("v2", encoding="utf-8")
            self.assertIn("/aquarium-init", hook.stale(root, "fr"))
            scene.write_text(json.dumps({"version": 2}), encoding="utf-8")  # never stamped: say nothing
            self.assertIsNone(hook.stale(root, "en"))

    def test_event_cli(self):
        self.assertEqual(event.event(["check", "gap", "rows differ"])["etape"], "ecart")
        with self.assertRaises(ValueError):
            event.event(["fact", "x" * 91])
        with self.assertRaises(ValueError):
            event.event(["fact", "the api_key is here"])


if __name__ == "__main__":
    unittest.main()
