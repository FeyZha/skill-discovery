"""Exercise the installer with two disposable users and no live model or client."""
from contextlib import contextmanager, redirect_stdout
from io import StringIO
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools import install_pool
from tools.skill_pool import STATE, match_catalog, refresh


class UserIsolationTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.a = Path(temp.name) / "garden"
        self.b = Path(temp.name) / "kitchen"
        for home in (self.a, self.b):
            home.mkdir()

    @contextmanager
    def profile(self, home):
        codex = home / ".codex"
        with patch.dict(os.environ, {"HOME": str(home), "USERPROFILE": str(home),
                                     "CODEX_HOME": str(codex)}), redirect_stdout(StringIO()):
            self.assertEqual(Path.home(), home)
            self.assertEqual(Path("~").expanduser(), home)
            self.assertEqual(Path(os.environ["CODEX_HOME"]), codex)
            for client in ("codex", "antigravity"):
                paths = install_pool.locations(client)
                for path in (*paths, paths[2].with_name("match.md")):
                    self.assertTrue(path.resolve().is_relative_to(home.resolve()))
            yield

    def add(self, home, folder, name, description):
        path = home / folder / name / "SKILL.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"---\nname: {name}\ndescription: {description}\n---\n", encoding="utf-8")
        return path

    def install(self, home, rows):
        with self.profile(home), patch.object(install_pool, "codex_skills", return_value=rows):
            install_pool.install(client="both")

    def check_user(self, home, expected, *, absent=()):
        with self.profile(home):
            pool = json.loads((home / STATE / "pool.json").read_text(encoding="utf-8"))["skills"]
            self.assertEqual(set(pool), set(expected))
            for client in ("codex", "antigravity"):
                catalog = install_pool.locations(client)[2]
                view = catalog.read_text(encoding="utf-8")
                compact = catalog.with_name("match.md").read_text(encoding="utf-8")
                source = "codex" if client == "codex" else "gemini"
                self.assertEqual(compact, match_catalog(pool, source))
                for value in absent:
                    self.assertNotIn(value, compact)
                    self.assertNotIn(value, view)
                self.assertEqual(view.count("- **"), len(expected))
                for name, (path, description, manual) in expected.items():
                    self.assertEqual(pool[name]["manual"], manual)
                    sources = list(pool[name]["sources"].values())
                    self.assertEqual(len(sources), 1)
                    relative = "~/" + path.relative_to(home).as_posix()
                    self.assertEqual(sources[0]["path"], relative)
                    self.assertEqual(sources[0]["description"], description)
                    self.assertIn(name, compact)
                    self.assertNotIn(relative, compact)
                    self.assertNotIn(str(path), compact)
                    if client == "codex" and "codex" in pool[name]["sources"] and not manual:
                        self.assertNotIn(description, compact)
                    else:
                        self.assertIn(description, compact)
                    line, = [s for s in view.splitlines() if f"**{name}**" in s]
                    self.assertIn(relative, line)
                    self.assertIn(description, line)
                    self.assertEqual("手动" in line, manual)

    def test_install_and_refresh_use_each_persons_names_paths_and_switches(self):
        name = "season-card"
        garden = self.add(self.a, ".codex/skills", name, "Sort seeds by planting date")
        (garden.parent / "agents").mkdir()
        (garden.parent / "agents/openai.yaml").write_text("policy:\n  allow_implicit_invocation: false\n")
        rows = [dict(name=name, path=str(garden), description="Sort seeds by planting date",
                     scope="user", enabled=True, pluginId=None)]
        jam = self.add(self.b, ".gemini/config/skills", name, "Sort jars by fruit")
        herbs = self.add(self.a, ".gemini/config/skills", "herb-beds", "Count seedlings")
        a = {name: (garden, "Sort seeds by planting date", True),
             "herb-beds": (herbs, "Count seedlings", False)}
        b = {name: (jam, "Sort jars by fruit", False)}
        self.install(self.a, rows)
        self.install(self.b, [])
        self.check_user(self.a, a, absent=("Sort jars by fruit",))
        self.check_user(self.b, b, absent=("Sort seeds by planting date", "herb-beds"))

        (self.a / STATE / "settings.json").write_text(json.dumps({"disabled": [name]}))
        herbs.unlink()
        bulbs = self.add(self.a, ".gemini/config/skills", "bulb-box", "Count flower bulbs")
        with self.profile(self.a):
            refresh(self.a, codex_rows=rows)
        self.check_user(self.a, {"bulb-box": (bulbs, "Count flower bulbs", False)},
                        absent=(name, "herb-beds"))
        self.check_user(self.b, b, absent=("bulb-box", "Sort seeds by planting date"))
        with self.profile(self.b):
            refresh(self.b, codex_rows=[])
        self.check_user(self.b, b, absent=("bulb-box", "Sort seeds by planting date"))

    def test_name_only_entries_are_private_to_their_codex_profile(self):
        name, description = "seed-chart", "Plot planting dates"
        path = self.add(self.a, ".codex/skills", name, description)
        rows = [dict(name=name, path=str(path), description=description,
                     scope="user", enabled=True, pluginId=None)]
        self.install(self.a, rows)
        self.install(self.b, [])
        self.check_user(self.a, {name: (path, description, False)})
        self.check_user(self.b, {}, absent=(name, description))
        with self.profile(self.a):
            refresh(self.a, codex_rows=[])
        self.check_user(self.a, {}, absent=(name, description))
        self.check_user(self.b, {}, absent=(name, description))

    def test_empty_install_has_no_preloaded_choices(self):
        self.install(self.a, [])
        self.check_user(self.a, {})

    def test_custom_folder_and_exclusions_are_local_to_one_user(self):
        for user in (self.a, self.b):
            self.add(user, "my tools", "orchard", "Sort apples by size")
            self.add(user, "my tools", "skip-this", "Do not index")
        config = self.a / STATE / "settings.json"
        config.parent.mkdir(parents=True)
        config.write_text(json.dumps({"extra_dirs": ["~/my tools"], "disabled": ["skip-this"]}))
        self.install(self.a, [])
        self.install(self.b, [])
        self.check_user(self.a, {"orchard": (self.a / "my tools/orchard/SKILL.md", "Sort apples by size", False)})
        self.check_user(self.b, {})
        config.write_text("{}")
        with self.profile(self.a):
            refresh(self.a, codex_rows=[])
        self.check_user(self.a, {})

    def test_relative_folders_do_not_turn_the_current_project_into_global_skills(self):
        config = self.a / STATE / "settings.json"
        config.parent.mkdir(parents=True)
        config.write_text(json.dumps({"extra_dirs": ["./private-folder"]}))
        with self.assertRaisesRegex(ValueError, "extra_dirs"):
            self.install(self.a, [])
        self.assertFalse((self.a / STATE / "pool.json").exists())
