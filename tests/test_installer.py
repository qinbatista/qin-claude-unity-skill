"""Install, roll back and uninstall against a throwaway Claude home and Qin Unity pack."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from support import PLUGIN, fake_group

import pack_sync
import packlib
from pack_sync import NAME, PackError


class InstallerTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.home = self.root / "claude-home"
        self.group = fake_group(self.root)
        self.target = self.home / "skills" / NAME
        for patch in (mock.patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": str(self.home)}),
                      mock.patch.object(pack_sync, "GROUP", self.group)):
            patch.start()
            self.addCleanup(patch.stop)

    def test_install_update_rollback_resume_uninstall(self):
        first = packlib.install()
        self.assertEqual((first["status"], first["version"]), ("installed", "1.0.0"))
        self.assertEqual(first["skills"], ["unity-code-skill", "unity-ui-skill"])
        state = packlib.status()
        self.assertTrue(state["aligned"] and state["shell_matches_checkout"])

        fake_group(self.root, "2.0.0")
        self.assertFalse(packlib.status()["aligned"])
        second = packlib.install()
        self.assertEqual((second["status"], second["previous_version"], second["version"]), ("updated", "1.0.0", "2.0.0"))

        self.assertEqual(packlib.rollback()["version"], "1.0.0")
        self.assertEqual(pack_sync.start_session(self.target), (None, False))
        self.assertEqual(packlib.status()["automatic_alignment"], "paused")
        packlib.install()
        self.assertEqual(packlib.status()["automatic_alignment"], "on")

        (self.target / "hooks/hooks.json").write_text("{}")
        self.assertFalse(packlib.status()["shell_matches_checkout"])
        removed = packlib.uninstall()
        self.assertFalse(self.target.exists())
        self.assertTrue(Path(removed["backup"]).is_dir())
        packlib.uninstall(purge_backups=True)
        self.assertFalse((self.home / "qin-skill-packs").exists())
        self.assertTrue((self.home / "skills").is_dir(), "the shared skills directory itself stays")
        self.assertEqual(packlib.uninstall()["status"], "not_installed")

    def test_refuses_unowned_target_and_duplicates(self):
        self.target.mkdir(parents=True)
        (self.target / "SKILL.md").write_text("someone else", encoding="utf-8")
        for refused in (packlib.install, packlib.uninstall):
            with self.assertRaises(PackError):
                refused()
        self.assertEqual((self.target / "SKILL.md").read_text(), "someone else")
        adopted = packlib.install(adopt=True)
        self.assertTrue(Path(adopted["backup"], "SKILL.md").exists(), "adopted directory is backed up, not deleted")

        duplicate = self.home / "skills/unity-ui-skill"
        duplicate.mkdir()
        (duplicate / "SKILL.md").write_text("---\nname: dup\n---\n", encoding="utf-8")
        with self.assertRaisesRegex(PackError, "duplicate"):
            packlib.install()
        self.assertEqual(len(packlib.install(force=True)["warnings"]), 1)
        packlib.uninstall(purge_backups=True)
        self.assertTrue((duplicate / "SKILL.md").exists(), "other Skills are preserved")

    def test_missing_qin_unity_is_refused_without_changes(self):
        pack_sync.shutil.rmtree(self.group)
        with self.assertRaisesRegex(PackError, "install qin-unity-skills"):
            packlib.install()
        self.assertFalse(self.target.exists())
        self.assertIn("install qin-unity-skills", packlib.status()["qin_unity_problem"])


if __name__ == "__main__":
    unittest.main()
