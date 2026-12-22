"""First install, upgrade and rollback in disposable profiles."""
from pathlib import Path
import json
import os
import tempfile
import unittest
from unittest.mock import patch

from tools import install_pool as installer
from tools.skill_pool import STATE, refresh


class InstallTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        self.state = self.home / STATE
        env = patch.dict(os.environ, {"USERPROFILE": temp.name, "HOME": temp.name,
                                      "CODEX_HOME": str(self.home / ".codex")})
        env.start()
        self.addCleanup(env.stop)
        self.assertEqual(Path.home(), self.home)
        self.assertEqual(Path("~").expanduser(), self.home)
        self.entry, self.advisor, self.catalog = installer.locations("codex")
        self.other, _, self.other_catalog = installer.locations("antigravity")
        self.match = self.catalog.with_name("match.md")
        self.other_match = self.other_catalog.with_name("match.md")
        self.entry.parent.mkdir(parents=True)
        self.user = "个人偏好\r\n仅测试".encode("utf-8")
        self.entry.write_bytes(self.user)
        self.rows = [dict(name="sample-orchard-sorter", path=str(self.home / "skills/sample-orchard-sorter/SKILL.md"),
                          scope="user", enabled=True, pluginId=None, description="My own description.")]
        client = patch.object(installer, "codex_skills", return_value=self.rows)
        client.start()
        self.addCleanup(client.stop)

    def test_default_clean_install_and_automatic_refresh_leave_gemini_alone(self):
        saved = installer.install()
        self.assertTrue(self.entry.read_bytes().startswith(self.user + b"\r\n"))
        self.assertIn("My own description.", self.catalog.read_text(encoding="utf-8"))
        compact = self.match.read_text(encoding="utf-8")
        self.assertIn("sample-orchard-sorter", compact)
        self.assertNotIn("My own description.", compact)
        self.assertIn("match.md", self.entry.read_text(encoding="utf-8"))
        self.assertTrue(self.advisor.is_file())
        self.assertIsNone(installer.install())
        self.assertEqual(self.entry.read_bytes().count(installer.START.encode()), 1)
        refresh(self.home, codex_rows=[])
        self.assertFalse((self.home / ".gemini").exists())
        refresh(self.home, codex_rows=self.rows)
        installer.restore(saved.name)
        self.assertEqual(self.entry.read_bytes(), self.user)
        self.assertFalse(self.advisor.exists())
        self.assertFalse(self.catalog.exists())
        self.assertFalse(self.match.exists())
        self.assertFalse((self.state / "clients.json").exists())

    def test_second_client_can_be_added_and_removed(self):
        installer.install()
        second = installer.install(client="both")
        self.assertTrue(self.other.read_text(encoding="utf-8").startswith("---\ntrigger: always_on"))
        self.assertTrue(self.other_catalog.is_file())
        self.assertIn("My own description.", self.other_catalog.read_text(encoding="utf-8"))
        self.assertIn("My own description.", self.other_match.read_text(encoding="utf-8"))
        installer.restore(second.name)
        self.assertFalse(self.other_match.exists())
        refresh(self.home, codex_rows=self.rows)
        self.assertTrue(self.catalog.exists())
        self.assertTrue(self.match.exists())
        self.assertFalse(self.other_match.exists())
        self.assertFalse(self.other_catalog.exists())
        self.assertFalse(self.other.exists())

    def test_match_damage_is_reported_and_restore_preserves_later_changes(self):
        initial = installer.install()
        expected = self.match.read_bytes()
        self.match.write_bytes(b"later change")
        with self.assertRaises(ValueError):
            installer.compare("codex")
        with self.assertRaises(ValueError):
            installer.restore(initial.name)
        self.assertEqual(self.match.read_bytes(), b"later change")
        self.assertTrue(self.catalog.is_file())
        repair = installer.install()
        self.assertEqual(self.match.read_bytes(), expected)
        installer.restore(repair.name)
        self.assertEqual(self.match.read_bytes(), b"later change")

    def test_legacy_rules_only_keeps_fallback_then_full_install_adds_match(self):
        installer.install()
        self.match.unlink()
        full = self.catalog.read_bytes()
        with patch.object(installer, "codex_skills", side_effect=AssertionError("unexpected scan")):
            installer.install(rules_only=True)
        self.assertEqual(self.catalog.read_bytes(), full)
        self.assertIn("catalog.md", self.entry.read_text(encoding="utf-8") +
                      self.advisor.read_text(encoding="utf-8"))
        self.assertFalse(self.match.exists())
        upgrade = installer.install()
        self.assertTrue(self.match.is_file())
        installer.restore(upgrade.name)
        self.assertFalse(self.match.exists())
        self.assertEqual(self.catalog.read_bytes(), full)

    def test_abort_before_touching_unmanaged_or_incomplete_configuration(self):
        self.other.parent.mkdir(parents=True)
        self.other.write_text("personal rule", encoding="utf-8")
        with self.assertRaises(ValueError):
            installer.install(client="both")
        self.assertEqual(self.entry.read_bytes(), self.user)
        self.assertFalse(self.advisor.exists())
        self.entry.write_bytes(self.user + installer.START.encode())
        with self.assertRaises(ValueError):
            installer.install()
        self.assertFalse(self.advisor.exists())

    def test_restore_refuses_later_user_edits_and_unknown_paths(self):
        saved = installer.install()
        change = self.entry.read_bytes() + b"new preference\n"
        self.entry.write_bytes(change)
        with self.assertRaises(ValueError):
            installer.restore(saved.name)
        self.assertEqual(self.entry.read_bytes(), change)
        self.assertTrue(self.catalog.exists())
        with self.assertRaises(ValueError):
            installer.restore("../invalid")
        (saved / "manifest.json").write_text(json.dumps({"../elsewhere": {}}))
        with self.assertRaises(ValueError):
            installer.restore(saved.name)

    def test_failure_rolls_back_existing_and_new_files(self):
        with patch.object(installer, "compare", side_effect=ValueError("check failed")):
            with self.assertRaisesRegex(ValueError, "check failed"):
                installer.install(client="both")
        self.assertEqual(self.entry.read_bytes(), self.user)
        self.assertFalse(self.other.exists())
        self.assertFalse(self.advisor.exists())
        self.assertFalse(self.match.exists())
        self.assertFalse(self.other_match.exists())
        self.assertFalse((self.state / "skill_pool.py").exists())

    def test_does_not_reenable_an_explicitly_disabled_advisor(self):
        self.rows.append(dict(name="skill-advisor", enabled=False))
        with self.assertRaisesRegex(ValueError, "disabled"):
            installer.install()
        self.assertEqual(self.entry.read_bytes(), self.user)
