"""The SessionStart hook works in every folder and never blocks a session."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from support import PLUGIN, built_plugin, fake_group

import pack_sync


def unity_project(root, version="6000.6.7f1"):
    (root / "Assets").mkdir(parents=True)
    (root / "ProjectSettings").mkdir()
    (root / "ProjectSettings" / "ProjectVersion.txt").write_text(f"m_EditorVersion: {version}\n", encoding="utf-8")
    return root


class SessionStartHookTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()

    def run_hook(self, cwd, source="startup", plugin=PLUGIN, text=None):
        env = {key: value for key, value in os.environ.items() if key not in ("CLAUDE_PROJECT_DIR", "CLAUDE_CONFIG_DIR")}
        env["HOME"] = str(self.root)
        done = subprocess.run([sys.executable, "-B", str(plugin / "hooks/session_start.py")], text=True, capture_output=True,
                              input=text or json.dumps({"cwd": str(cwd), "source": source}), timeout=60, env=env, cwd=self.root)
        self.assertEqual((done.returncode, done.stderr), (0, ""))
        return json.loads(done.stdout)

    def context(self, *arguments, **options):
        return self.run_hook(*arguments, **options)["hookSpecificOutput"]["additionalContext"]

    def test_routes_unity_work_in_any_folder(self):
        for source in ("startup", "resume", "clear", "compact"):
            context = self.context(self.root, source=source)
            for expected in ("the user does not name it", "拆图", "优化", "unity-code-skill", f"{PLUGIN}/claude/host.md", "Never open a Unity",
                             f"{PLUGIN}/claude/background-only.md"):
                self.assertIn(expected, context)
            self.assertNotIn("Unity project detected", context)
            self.assertLess(len(context), 1000)

    def test_adds_project_facts_from_a_subfolder(self):
        project = unity_project(self.root / "Game")
        (project / "Assets/Scripts").mkdir()
        (project / "Cache").mkdir()
        for cwd in (project, project / "Assets/Scripts"):
            context = self.context(cwd)
            self.assertIn("Unity 6000.6.7f1", context)
            self.assertIn("unity-performance-skill", context)
            self.assertNotIn("tagged Unity run", context)
            self.assertLess(len(context), 1300)

    def test_reports_outstanding_tagged_run(self):
        plugin = built_plugin()
        project = unity_project(self.root / "Game")
        run = project / "Cache/temp-hook-case"
        run.mkdir(parents=True)
        tool = plugin / "skills/unity-code-skill/scripts/unity_task_workspace.py"
        subprocess.run([sys.executable, "-B", str(tool), "begin", "--project", str(project), "--run", str(run), "--task", "hook-case"],
                       capture_output=True, check=True, timeout=30)
        self.assertIn("1 tagged Unity run(s) remain in Cache/ (temp-hook-case", self.context(project, plugin=plugin).replace(str(run), run.name))

    def test_aligned_update_is_announced_and_loaded_in_the_same_session(self):
        group = fake_group(self.root)
        pack_sync.publish(PLUGIN, group, self.root / ".claude")
        target = self.root / ".claude/skills" / pack_sync.NAME
        (group / "Cache/action").write_text("1.1.0")
        first = self.run_hook(self.root, plugin=target)
        self.assertIn("1.0.0 → 1.1.0", first["systemMessage"])
        self.assertIs(first["hookSpecificOutput"]["reloadSkills"], True)
        self.assertIn("Qin Unity Skills 1.1.0", first["hookSpecificOutput"]["additionalContext"])
        second = self.run_hook(self.root, plugin=target)
        self.assertNotIn("systemMessage", second)
        self.assertNotIn("reloadSkills", second["hookSpecificOutput"])

    def test_survives_bad_input_and_a_damaged_installation(self):
        for text in ("not json", "[]"):
            self.assertIn("Qin Unity Skills", self.context(self.root, text=text))
        group = fake_group(self.root)
        pack_sync.publish(PLUGIN, group, self.root / ".claude")
        target = self.root / ".claude/skills" / pack_sync.NAME
        (self.root / ".claude/qin-skill-packs" / f"{pack_sync.NAME}.daily.json").mkdir()
        self.assertIn("原因", self.run_hook(self.root, plugin=target)["systemMessage"])


if __name__ == "__main__":
    unittest.main()
