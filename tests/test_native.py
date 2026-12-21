"""Opt-in integration test using a disposable Codex home, never the real switches."""
import json
import os
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch

from tools.skill_pool import codex_skills, refresh


@unittest.skipUnless(os.environ.get("SKILL_POOL_NATIVE_TEST") == "1", "requires installed Codex CLI")
class NativeTest(unittest.TestCase):
    def test_native_install_disable_enable_and_remove(self):
        tmp = tempfile.TemporaryDirectory()
        try:
            home = Path(tmp.name)
            codex = home / ".codex"
            codex.mkdir()
            name = "pool-example-numbers"
            file = codex / "skills" / name / "SKILL.md"
            file.parent.mkdir(parents=True)
            views = [home / path / "skill-advisor/references/catalog.md"
                     for path in (".agents/skills", ".gemini/config/skills")]

            def check(expected):
                rows = codex_skills(home)
                active = [r["enabled"] for r in rows if r["name"] == name]
                self.assertEqual(active, [] if expected is None else [expected])
                refresh(home, codex_rows=rows)
                for view in views:
                    self.assertEqual(name in view.read_text(encoding="utf-8"), bool(expected))

            with patch.dict(os.environ, {"CODEX_HOME": str(codex)}):
                check(None)
                file.write_text(f"---\nname: {name}\ndescription: Sample for sorting cards\n---\nSort cards.\n")
                check(True)
                for value in (False, True):
                    config = f"[[skills.config]]\npath = {json.dumps(str(file))}\nenabled = {json.dumps(value)}\n"
                    (codex / "config.toml").write_text(config, encoding="utf-8")
                    check(value)
                file.unlink()
                check(None)
        finally:
            # The native client's helper may still hold a directory handle on Windows.
            deadline = time.monotonic() + 30
            while True:
                try:
                    tmp.cleanup()
                    break
                except PermissionError as exc:
                    if getattr(exc, "winerror", None) != 32 or time.monotonic() >= deadline:
                        raise
                    time.sleep(.25)
