"""Opt in with a local PyYAML wheel directory. Never register a task or send a prompt."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

ROOT = Path(__file__).resolve().parents[1]
WHEELS = os.environ.get("SKILL_DISCOVERY_WHEELHOUSE")


@unittest.skipUnless(os.name == "nt" and WHEELS, "Windows native install test, needs a local wheelhouse")
class WindowsSetup(unittest.TestCase):
    def test_local_install_with_disposable_profile(self):
        binary = shutil.which("codex.exe")
        if not binary:
            vendor = Path.home() / "AppData/Roaming/npm/node_modules/@openai/codex/node_modules/@openai/codex-win32-x64/vendor"
            binary = next(vendor.glob("*/bin/codex.exe"))
        temp = tempfile.TemporaryDirectory()
        try:
            home = Path(temp.name) / "新用户 profile"
            codex = home / ".codex"
            skill = codex / "skills/sample-orchard-sorter/SKILL.md"
            skill.parent.mkdir(parents=True)
            skill.write_text("---\nname: sample-orchard-sorter\ndescription: My custom wording\n---\nHidden instructions.\n")
            entry = codex / "AGENTS.md"
            entry.write_bytes(b"Keep my rules.\r\n")
            env = dict(os.environ, HOME=str(home), USERPROFILE=str(home), CODEX_HOME=str(codex),
                       APPDATA=str(home / "Roaming"), LOCALAPPDATA=str(home / "AppData"),
                       PYTHONIOENCODING="utf-8", PIP_NO_INDEX="1", PIP_CONFIG_FILE=os.devnull,
                       PIP_FIND_LINKS=Path(WHEELS).resolve().as_uri(), PIP_NO_CACHE_DIR="1",
                       PATH=str(Path(binary).parent) + os.pathsep + os.environ["PATH"])
            def run(*args):
                return subprocess.run(args, cwd=ROOT, env=env, timeout=100, check=True,
                                      stdout=subprocess.PIPE).stdout

            # Verify isolation before starting the installer.
            run(sys.executable, "-B", "-c",
                "import sys,pathlib; assert pathlib.Path.home()==pathlib.Path(sys.argv[1])", str(home))
            setup = ["powershell.exe", "-NoProfile", "-NonInteractive", "-File", str(ROOT / "install.ps1"),
                     "-Python", sys.executable]
            run(*setup, "-Client", "codex")
            state = home / ".local/share/skill-discovery"
            self.assertFalse(state.exists())
            run(*setup, "-Apply")
            self.assertIn(b"Keep my rules.\r\n", entry.read_bytes())
            self.assertEqual(entry.read_bytes().count(b"skill-advisor:start"), 1)
            self.assertFalse((home / ".gemini/config/rules/skill-selection.md").exists())
            self.assertFalse((home / ".gemini/config/skills/skill-advisor").exists())
            self.assertIn("sample-orchard-sorter", json.loads((state / "pool.json").read_bytes())["skills"])
            self.assertNotIn(b"Hidden instructions", (state / "pool.json").read_bytes())
            second = home / ".gemini/config/skills/only-here/SKILL.md"
            second.parent.mkdir(parents=True, exist_ok=True)
            second.write_text("---\nname: only-here\ndescription: A second source\n---\n")
            run(*setup, "-Client", "both", "-Apply")
            for folder in (".agents/skills", ".gemini/config/skills"):
                view = home / folder / "skill-advisor/references/catalog.md"
                self.assertIn("**only-here**", view.read_text(encoding="utf-8"))
            backup = max((state / "backups").iterdir())
            python = state / "venv/Scripts/python.exe"
            run(python, "-B", "tools/install_pool.py", "--apply", "--restore", backup.name)
            self.assertFalse((home / ".gemini/config/skills/skill-advisor/SKILL.md").exists())
            self.assertTrue(second.is_file())
            self.assertTrue((home / ".agents/skills/skill-advisor/SKILL.md").exists())
        finally:
            deadline = time.monotonic() + 30
            while True:
                try:
                    temp.cleanup()
                    break
                except PermissionError as error:
                    if error.winerror != 32 or time.monotonic() >= deadline:
                        raise
                    time.sleep(.3)
