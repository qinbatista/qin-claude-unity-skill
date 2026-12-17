"""Automatic alignment against a throwaway home, Qin Unity pack and companion repositories."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest import mock

from support import PLUGIN, fake_group

import pack_sync
from pack_sync import NAME, PackError


class SyncTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.home = self.root / ".claude"
        self.group = fake_group(self.root)
        self.target = self.home / "skills" / NAME
        pack_sync.publish(PLUGIN, self.group, self.home)

    def start(self):
        return pack_sync.start_session(self.target, self.group, self.home)

    def action(self, text):
        (self.group / "Cache/action").write_text(text)

    def calls(self):
        return int((self.group / "Cache/calls").read_text())

    def aligned(self):
        return pack_sync.read_plugin(self.target) == pack_sync.read_group(self.group)

    def test_publish_copies_content_and_version_exactly(self):
        self.assertTrue(self.aligned())
        self.assertEqual(json.loads((self.target / pack_sync.MANIFEST).read_text())["version"], "1.0.0")
        self.assertTrue((self.target / "skills/unity-ui-skill/agents/openai.yaml").is_file())
        self.assertFalse((self.target / "skills/Cache").exists())
        for shell in ("hooks/hooks.json", "hooks/pack_sync.py", "claude/host.md", "agents/unity-runtime-reviewer.md"):
            self.assertEqual((self.target / shell).read_bytes(), (PLUGIN / shell).read_bytes())

    def test_first_start_of_a_day_checks_github_once(self):
        self.action("1.1.0")
        message, changed = self.start()
        self.assertTrue(changed)
        self.assertIn("1.0.0 → 1.1.0", message)
        self.assertTrue(self.aligned())
        self.assertEqual(self.start(), (None, False))
        self.assertEqual(self.calls(), 1)
        record = self.home / "qin-skill-packs" / f"{NAME}.daily.json"
        record.write_text('{"day": "2000-01-01"}')
        self.start()
        self.assertEqual(self.calls(), 2)

    def test_later_start_picks_up_added_changed_and_removed_skills(self):
        self.start()
        fake_group(self.root, "2.0.0", ("unity-code-skill", "unity-vfx-skill"))
        pack_sync.shutil.rmtree(self.group / "unity-ui-skill")
        _, changed = self.start()
        self.assertTrue(changed and self.aligned())
        self.assertEqual(pack_sync.skill_names(self.target / "skills"), ["unity-code-skill", "unity-vfx-skill"])
        self.assertEqual(self.calls(), 1)

    def test_same_version_with_different_content_is_not_aligned(self):
        self.start()
        (self.target / "skills/unity-ui-skill/SKILL.md").write_text("local edit")
        _, changed = self.start()
        self.assertTrue(changed and self.aligned())
        backups = list((self.home / "qin-skill-packs/backups" / NAME).iterdir())
        self.assertEqual((backups[-1] / "skills/unity-ui-skill/SKILL.md").read_text(), "local edit")

    def test_offline_day_reports_once_and_keeps_working(self):
        self.action("fail")
        message, changed = self.start()
        self.assertIn("no network", message)
        self.assertFalse(changed)
        self.assertEqual(self.start(), (None, False))

    def test_unusable_release_keeps_the_previous_version(self):
        self.start()
        before = pack_sync.read_plugin(self.target)
        entry = self.group / "unity-ui-skill/SKILL.md"
        good = entry.read_text()
        manifest = self.group / "plugin.json"
        cases = [lambda: entry.write_text("no frontmatter"), lambda: manifest.write_text("{"),
                 lambda: (self.group / "unity-ui-skill/link.md").symlink_to(entry)]
        for damage in cases:
            damage()
            message, changed = self.start()
            self.assertTrue(message)
            self.assertFalse(changed)
            self.assertEqual(pack_sync.read_plugin(self.target), before)
            entry.write_text(good)
            manifest.write_text('{"version": "1.0.0"}')
        (self.group / "unity-ui-skill/link.md").unlink()
        self.assertEqual(self.start(), (None, False))
        pack_sync.shutil.rmtree(self.group)
        self.assertIn("install qin-unity-skills", self.start()[0])
        self.assertEqual(pack_sync.read_plugin(self.target), before)

    def test_failed_swap_restores_the_previous_version(self):
        before = pack_sync.read_plugin(self.target)
        fake_group(self.root, "3.0.0")
        replace = os.replace

        def fail_on_install(source, destination):
            if Path(destination) == self.target and "staging" in str(source):
                raise OSError("disk full")
            replace(source, destination)

        with mock.patch("pack_sync.os.replace", fail_on_install), self.assertRaisesRegex(PackError, "disk full"):
            pack_sync.publish(self.target, self.group, self.home)
        self.assertEqual(pack_sync.read_plugin(self.target), before)
        self.assertFalse((self.home / "qin-skill-packs/staging").exists())

    def test_source_that_changes_during_the_copy_is_refused(self):
        before = pack_sync.read_plugin(self.target)
        fake_group(self.root, "3.0.0")
        copy = pack_sync.copy_files

        def copy_then_change(source, destination, files):
            copy(source, destination, files)
            if source == self.group:
                (self.group / "unity-ui-skill/late.md").write_text("late")

        with mock.patch("pack_sync.copy_files", copy_then_change), self.assertRaisesRegex(PackError, "changed while"):
            pack_sync.publish(self.target, self.group, self.home)
        self.assertEqual(pack_sync.read_plugin(self.target), before)

    def test_only_this_installation_is_aligned_and_a_rollback_holds(self):
        self.assertEqual(pack_sync.start_session(PLUGIN, self.group, self.home), (None, False))
        receipt = self.home / "qin-skill-packs" / f"{NAME}.json"
        receipt.write_text(json.dumps({**json.loads(receipt.read_text()), "hold": True}))
        fake_group(self.root, "4.0.0")
        self.assertEqual(self.start(), (None, False))
        self.assertFalse(self.aligned())

    def test_sessions_that_start_together_publish_once(self):
        self.action("5.0.0")
        event = json.dumps({"hook_event_name": "SessionStart", "source": "startup", "cwd": str(self.root)})
        env = {**os.environ, "HOME": str(self.root), "CLAUDE_CONFIG_DIR": str(self.home)}
        env.pop("CLAUDE_PROJECT_DIR", None)

        def session(_):
            return subprocess.run([sys.executable, "-B", str(self.target / "hooks/session_start.py")], input=event,
                                  env=env, capture_output=True, text=True, timeout=60)

        with ThreadPoolExecutor(5) as pool:
            results = list(pool.map(session, range(5)))
        for done in results:
            self.assertEqual((done.returncode, done.stderr), (0, ""))
            self.assertIn("5.0.0", json.loads(done.stdout)["hookSpecificOutput"]["additionalContext"])
        self.assertEqual(self.calls(), 1)
        self.assertTrue(self.aligned())
        self.assertEqual(len(list((self.home / "qin-skill-packs/backups" / NAME).iterdir())), 1)


class CompanionTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.source, self.local = self.root / "source", self.root / "local"
        self.lock = self.root / ".lock"
        self.git(self.root, "init", "-q", "-b", "main", str(self.source))
        self.commit(self.source, "one")
        self.git(self.root, "clone", "-q", str(self.source), str(self.local))

    def git(self, root, *arguments):
        identity = ["-c", "user.name=Test", "-c", "user.email=test@example.invalid", "-c", "commit.gpgsign=false"]
        return subprocess.run(["git", "-C", str(root), *identity, *arguments], check=True, capture_output=True, text=True).stdout.strip()

    def commit(self, root, text, name="file.txt"):
        (root / name).write_text(text)
        self.git(root, "add", "-A")
        self.git(root, "commit", "-qm", text)
        return self.git(root, "rev-parse", "HEAD")

    def update(self):
        pack_sync.update_companion(self.local, self.lock)
        return self.git(self.local, "rev-parse", "HEAD")

    def test_clean_main_follows_github(self):
        tip = self.commit(self.source, "two")
        self.assertEqual(self.update(), tip)
        self.assertFalse(self.lock.exists())

    def test_work_in_progress_is_left_alone(self):
        start = self.git(self.local, "rev-parse", "HEAD")
        self.commit(self.source, "two")
        (self.local / "draft.txt").write_text("draft")
        self.assertEqual(self.update(), start)
        (self.local / "draft.txt").unlink()
        self.lock.mkdir()
        self.assertEqual(self.update(), start)
        self.lock.rmdir()
        self.git(self.local, "switch", "-qc", "topic")
        self.assertEqual(self.update(), start)

    def test_unpushed_commits_stay_and_divergence_is_reported(self):
        ahead = self.commit(self.local, "mine", "mine.txt")
        self.assertEqual(self.update(), ahead)
        self.commit(self.source, "theirs")
        with self.assertRaisesRegex(PackError, "diverged"):
            self.update()
        self.assertEqual(self.git(self.local, "rev-parse", "HEAD"), ahead)


if __name__ == "__main__":
    unittest.main()
