"""The handoff to Unity's official Skill names every guide once and matches the installed plugin."""
import os
import re
import unittest
from pathlib import Path

from support import PLUGIN

HANDOFF = PLUGIN / "skills" / "unity-code-skill" / "references" / "official-unity-skill.md"
TOPIC_SECTIONS = ("## Official guide leads", "## This pack leads")
INDEX_ENTRY = re.compile(r"^- \*\*([a-z0-9-]+)\*\*:", re.M)


def routed_guides():
    """Guide names from the official-guide column of both routing tables."""
    text = HANDOFF.read_text(encoding="utf-8")
    guides = []
    for heading in TOPIC_SECTIONS:
        section = text.split(heading + "\n", 1)[1].split("\n## ", 1)[0]
        rows = [line.strip("|").split("|") for line in section.splitlines() if line.startswith("|")]
        for row in rows[2:]:
            guides += re.findall(r"`([a-z0-9-]+)`", row[1])
    return guides


def installed_index():
    """Newest installed using-unity/SKILL.md from the Claude app or the plugin marketplace cache."""
    claude_home = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude")
    app_sessions = Path.home() / "Library" / "Application Support" / "Claude" / "local-agent-mode-sessions"
    found = list(app_sessions.glob("*/*/rpm/plugin_*/skills/using-unity/SKILL.md"))
    found += (claude_home / "plugins").glob("**/skills/using-unity/SKILL.md")
    return max(found, key=lambda path: path.stat().st_mtime, default=None)


class OfficialUnityHandoffTests(unittest.TestCase):
    def test_each_guide_has_one_leader(self):
        guides = routed_guides()
        self.assertTrue(guides, "no guides parsed from the routing tables")
        self.assertEqual(sorted(guides), sorted(set(guides)), "a guide is routed twice")

    def test_routing_matches_the_installed_plugin(self):
        index = installed_index()
        if index is None:
            self.skipTest("Unity's official plugin is not installed")
        official = set(INDEX_ENTRY.findall(index.read_text(encoding="utf-8")))
        self.assertTrue(official, f"no guides parsed from {index}")
        routed = set(routed_guides())
        self.assertEqual(sorted(official - routed), [], "official guides without a route")
        self.assertEqual(sorted(routed - official), [], "routes to guides the plugin no longer has")


if __name__ == "__main__":
    unittest.main()
