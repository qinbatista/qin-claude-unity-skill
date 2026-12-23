"""The Claude shell is well formed, and the built plugin loads every Qin Unity Skill."""
import json
import re
import unittest

from support import PLUGIN, REPO, built_plugin, frontmatter

import pack_sync

MAX_LISTING_CHARS = 1536  # Claude Code truncates a longer description in the Skill listing.


class StructureTests(unittest.TestCase):
    def test_repository_holds_no_copy_of_the_skills_or_version(self):
        self.assertFalse((PLUGIN / "skills").exists(), "the Skills come from Qin Unity at build time")
        data = json.loads((PLUGIN / pack_sync.MANIFEST).read_text(encoding="utf-8"))
        self.assertEqual(data["name"], REPO.name)
        self.assertNotIn("version", data, "the version comes from Qin Unity at build time")

    def test_built_plugin_equals_qin_unity(self):
        plugin = built_plugin()
        self.assertEqual(pack_sync.read_plugin(plugin), pack_sync.read_group(pack_sync.GROUP))

    def test_every_shared_skill_is_listed_completely(self):
        plugin = built_plugin()
        for name in pack_sync.skill_names(plugin / "skills"):
            fields, _ = frontmatter(plugin / "skills" / name / "SKILL.md")
            self.assertEqual(fields["name"], name)
            self.assertLessEqual(len(fields["description"]), MAX_LISTING_CHARS, name)

    def test_hooks_and_agents_are_well_formed(self):
        hooks = json.loads((PLUGIN / "hooks/hooks.json").read_text(encoding="utf-8"))["hooks"]
        self.assertEqual(list(hooks), ["SessionStart", "PreToolUse"])
        for group in hooks["PreToolUse"]:
            self.assertIn("${CLAUDE_PLUGIN_ROOT}/hooks/window_guard.py", group["hooks"][0]["command"])
            for tool in ("Bash", "Write", "Edit", "mcp__terminal__run_in_terminal", "mcp__computer-use__open_application"):
                self.assertTrue(re.fullmatch(group["matcher"], tool), tool)
        for group in hooks["SessionStart"]:
            for hook in group["hooks"]:
                self.assertIn("${CLAUDE_PLUGIN_ROOT}/hooks/session_start.py", hook["command"])
                # The daily check can spend 80 s on Qin Unity, 2 x 20 s on fetches and 90 s waiting for another session.
                self.assertGreaterEqual(hook["timeout"], 80 + 2 * 20 + 90 + 15)
        for agent in sorted((PLUGIN / "agents").glob("*.md")):
            fields, body = frontmatter(agent)
            self.assertEqual(fields["name"], agent.stem)
            self.assertTrue(fields["description"] and body.strip())

    def test_shell_has_no_private_paths(self):
        private = re.compile(r"/Users/[A-Za-z0-9._-]+/|LLM Memory/Projects/")
        hits = [str(path) for path in PLUGIN.rglob("*") if path.is_file() and private.search(path.read_text(encoding="utf-8"))]
        self.assertEqual(hits, [])


if __name__ == "__main__":
    unittest.main()
