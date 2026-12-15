import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

from support import PLUGIN

HOOK = PLUGIN / "hooks" / "session_start.py"


def run_hook(cwd):
    env = {key: value for key, value in os.environ.items() if key != "CLAUDE_PROJECT_DIR"}
    started = time.monotonic()
    completed = subprocess.run([sys.executable, "-B", str(HOOK)], input=json.dumps({"cwd": str(cwd), "source": "startup"}),
                               capture_output=True, text=True, timeout=30, env=env)
    return completed, time.monotonic() - started


def unity_project(root, version="6000.6.7f1"):
    (root / "Assets").mkdir(parents=True)
    (root / "ProjectSettings").mkdir()
    (root / "ProjectSettings" / "ProjectVersion.txt").write_text(f"m_EditorVersion: {version}\n", encoding="utf-8")
    return root


class UnitySessionStartHookTests(unittest.TestCase):
    def test_silent_outside_unity_projects(self):
        with tempfile.TemporaryDirectory() as directory:
            completed, elapsed = run_hook(directory)
        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertEqual(completed.stdout.strip(), "", "the Unity hook must add no context outside Unity projects")
        self.assertLess(elapsed, 5)

    def test_routes_inside_unity_project_and_subfolder(self):
        with tempfile.TemporaryDirectory() as directory:
            root = unity_project(Path(directory) / "Game")
            (root / "Assets" / "Scripts").mkdir()
            for cwd in (root, root / "Assets" / "Scripts"):
                completed, _ = run_hook(cwd)
                self.assertEqual(completed.returncode, 0, completed.stderr)
                payload = json.loads(completed.stdout)["hookSpecificOutput"]
                self.assertEqual(payload["hookEventName"], "SessionStart")
                self.assertIn("Unity 6000.6.7f1", payload["additionalContext"])
                self.assertIn("unity-performance-skill", payload["additionalContext"])
                self.assertLess(len(payload["additionalContext"]), 800, "routing context must stay compact")

    def test_empty_cache_adds_no_run_signal(self):
        with tempfile.TemporaryDirectory() as directory:
            root = unity_project(Path(directory) / "Game")
            (root / "Cache").mkdir()
            context = json.loads(run_hook(root)[0].stdout)["hookSpecificOutput"]["additionalContext"]
        self.assertNotIn("tagged Unity run", context)

    def test_reports_outstanding_tagged_run(self):
        tool = PLUGIN / "skills" / "unity-code-skill" / "scripts" / "unity_task_workspace.py"
        with tempfile.TemporaryDirectory() as directory:
            root = unity_project(Path(directory).resolve() / "Game")
            run = root / "Cache" / "temp-hook-case"
            run.mkdir(parents=True)
            begun = subprocess.run([sys.executable, "-B", str(tool), "begin", "--project", str(root), "--run", str(run),
                                    "--task", "hook-case"], capture_output=True, text=True, timeout=30)
            self.assertEqual(begun.returncode, 0, begun.stderr)
            context = json.loads(run_hook(root)[0].stdout)["hookSpecificOutput"]["additionalContext"]
        self.assertIn("1 tagged Unity run(s)", context)
        self.assertIn("temp-hook-case", context)

    def test_survives_bad_input(self):
        completed = subprocess.run([sys.executable, "-B", str(HOOK)], input="not json", capture_output=True, text=True,
                                   timeout=30, cwd=tempfile.gettempdir())
        self.assertEqual(completed.returncode, 0)


if __name__ == "__main__":
    unittest.main()
