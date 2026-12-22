"""Consumer tests: use a disposable home, real settings files and the public pool interface."""
import json
import tempfile
import unittest
from pathlib import Path

from tools.skill_pool import refresh


class PoolTest(unittest.TestCase):
    def test_match_view_uses_session_names_without_hiding_other_sources(self):
        from tools.skill_pool import match_catalog

        native = self.add(".agents/skills", "shape-guide")
        self.add(".gemini/config/skills", "shape-guide", "Gemini shape instructions")
        portable = self.add(".pi/agent/skills", "pi-cards", "Arrange picture cards")
        rows = [dict(name="shape-guide", path=str(native), enabled=True, scope="user",
                     description="Codex shape instructions", pluginId=None)]
        skills = refresh(self.home, codex_rows=rows)["skills"]
        codex, gemini = [path.read_text(encoding="utf-8") for path in self.matches]
        for client, text in [("codex", codex), ("gemini", gemini)]:
            self.assertEqual(text, match_catalog(skills, client))
            self.assertEqual(text.count("shape-guide"), 1)
            self.assertIn("**pi-cards**", text)
            self.assertIn("Arrange picture cards", text)
            self.assertNotIn("PRIVATE_BODY", text)
            self.assertNotIn("/SKILL.md", text)
            self.assertNotIn("Codex shape instructions", text)
        self.assertNotIn("**shape-guide**", codex)
        self.assertNotIn("Gemini shape instructions", codex)
        self.assertIn("**shape-guide**", gemini)
        self.assertIn("Gemini shape instructions", gemini)
        fallback = self.views[0].read_text(encoding="utf-8")
        self.assertIn("Codex shape instructions", fallback)
        for path in (native, portable):
            self.assertIn(path.relative_to(self.home).as_posix(), fallback)

    def test_disabled_path_cannot_win_via_a_shared_folder_when_another_copy_is_active(self):
        good = self.add(".agents/skills", "labels")
        old = self.add(".codex/skills", "labels", "parked copy")
        cfg = self.home / ".gemini/config/skills.json"
        cfg.parent.mkdir(parents=True)
        cfg.write_text('{"entries":[{"path":"~/.codex/skills"}]}')
        rows = [dict(name="labels", path=str(p), enabled=p == good, scope="user",
                     description="valid copy", pluginId=None) for p in (good, old)]
        refresh(self.home, codex_rows=rows)
        self.assertNotIn("parked copy", self.views[1].read_text(encoding="utf-8"))

    def test_foreign_plugin_is_marked_as_native_and_body_never_in_catalog(self):
        path = self.add(".codex/plugins/cache/demo/skills", "paper")
        refresh(self.home, codex_rows=[dict(name="demo:paper", enabled=True, scope="user",
                    pluginId="demo@fixture", description="print reports", path=str(path))])
        self.assertIn("Codex 专属", self.views[1].read_text(encoding="utf-8"))
        self.assertNotIn("PRIVATE_BODY", self.views[0].read_text(encoding="utf-8"))

    def test_live_pool_detects_new_skill_and_disablement_without_manual_sync(self):
        from tools.skill_pool import watch
        import threading
        import time

        stop = threading.Event()
        worker = threading.Thread(target=watch, args=(self.home,), kwargs={
            "fetch": lambda home: [], "stop": stop, "interval": 0.05
        }, daemon=True)
        worker.start()
        self.addCleanup(worker.join, 3)
        self.addCleanup(stop.set)

        def wait_for(active):
            for _ in range(60):
                if all(p.exists() and ("**fresh**" in p.read_text(encoding="utf-8")) == active
                       for p in self.views + self.matches):
                    return
                time.sleep(.05)
            self.fail(f"missed update: {active}")

        wait_for(False)
        self.add(".gemini/config/skills", "fresh")
        wait_for(True)
        self.matches[0].write_text("damaged", encoding="utf-8")
        wait_for(True)
        self.matches[1].unlink()
        wait_for(True)
        (self.home / ".local/share/skill-discovery/settings.json").write_text('{"disabled":["fresh"]}')
        wait_for(False)

    def test_repeat_refresh_keeps_unchanged_files_and_restores_one_damaged_view(self):
        import os
        self.add(".pi/agent/skills", "card")
        originals = self.catalogs()
        os.utime(self.views[0], (1000000000, 1000000000))
        self.views[1].write_text("old version")
        self.assertEqual(originals, self.catalogs())
        self.assertEqual(self.views[0].stat().st_mtime, 1000000000)

    def test_partially_downloaded_skill_cannot_break_other_recommendations(self):
        self.add(".pi/agent/skills", "ready")
        for name, desc in [("broken", "["), ("empty", ""), ("fake", "|-\n  line one\n  - **injected**: abc")]:
            self.add(".gemini/config/skills", name, desc)
        for text in self.catalogs():
            self.assertIn("**ready**", text)
            self.assertNotIn("**broken**", text)
            self.assertNotIn("**empty**", text)
            self.assertNotIn("\n- **injected**", text)

    def test_active_custom_gemini_directory_follows_include_list_and_pool_disable(self):
        for name in ("usable", "omitted"):
            self.add("external", name)
        cfg = self.home / ".gemini/config/skills.json"
        cfg.parent.mkdir(parents=True)
        cfg.write_text(json.dumps({"entries": [{"path": "~/external", "include_only": ["usable"]}]}))
        for text in self.catalogs():
            self.assertIn("**usable**", text)
            self.assertNotIn("**omitted**", text)
        switch = self.home / ".local/share/skill-discovery/settings.json"
        switch.write_text(json.dumps({"disabled": ["usable"]}))
        for text in self.catalogs():
            self.assertNotIn("**usable**", text)

    def test_disabled_duplicate_does_not_resurface_from_another_home_or_cache(self):
        path = self.add(".agents/skills", "parked")
        self.add(".claude/skills", "parked")
        self.add(".codex/plugins/cache/unused/skills", "uninstalled")
        self.add(".orca/bots/other/skills", "personal")
        self.add(".pi/agent/skills", "useful")
        self.add(".gemini/config/skills", "skill-advisor")
        rows = [dict(name="parked", enabled=False, path=str(path), scope="user", pluginId=None)]
        state = refresh(self.home, codex_rows=rows)
        self.assertEqual(set(state["skills"]), {"useful"})
        for match in self.matches:
            text = match.read_text(encoding="utf-8")
            self.assertNotIn("parked", text)
            self.assertIn("**useful**", text)

    def test_one_entry_preserves_local_paths_and_manual_flag_across_sources(self):
        a = self.add(".agents/skills", "cards")
        b = self.add(".gemini/config/skills", "cards")
        c = self.add(".codex/skills", "cards", "obsolete copy")
        (a.parent / "agents").mkdir()
        (a.parent / "agents/openai.yaml").write_text("policy:\n  allow_implicit_invocation: false\n")
        rows = [dict(name="cards", path=str(p), scope="user", pluginId=None,
                     description="make index cards", enabled=p != c) for p in (c, a)]
        refresh(self.home, codex_rows=rows)
        pool = json.loads((self.home / ".local/share/skill-discovery/pool.json").read_text(encoding="utf-8"))
        self.assertEqual(list(pool["skills"]), ["cards"])
        for view, wanted in zip(self.views, [a, b]):
            txt = view.read_text(encoding="utf-8")
            self.assertEqual(txt.count("**cards**"), 1)
            self.assertIn("手动", txt)
            self.assertIn(wanted.relative_to(self.home).as_posix(), txt)
            self.assertNotIn("obsolete", txt)
            compact = view.with_name("match.md").read_text(encoding="utf-8")
            self.assertEqual(compact.count("**cards**"), 1)
            self.assertIn("make index cards", compact)
            self.assertNotIn(wanted.relative_to(self.home).as_posix(), compact)
            self.assertNotIn("obsolete", compact)

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.views = [self.home / path / "skill-advisor/references/catalog.md"
                      for path in (".agents/skills", ".gemini/config/skills")]
        self.matches = [view.with_name("match.md") for view in self.views]

    def add(self, folder, name, description="make index cards"):
        path = self.home / folder / name / "SKILL.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"---\nname: {name}\ndescription: {description}\n---\nPRIVATE_BODY\n", encoding="utf-8")
        return path

    def catalogs(self):
        refresh(self.home, codex_rows=[])
        return [p.read_text(encoding="utf-8") for p in self.views]

    def test_new_and_removed_skill_follow_installation_on_both_sides(self):
        path = self.add(".gemini/config/skills", "new-cards")
        for text in self.catalogs():
            self.assertIn("**new-cards**", text)
            self.assertIn("make index cards", text)
            self.assertNotIn("PRIVATE_BODY", text)
        path.unlink()
        for text in self.catalogs():
            self.assertNotIn("**new-cards**", text)

    def test_native_switches_control_user_system_and_plugin_availability(self):
        rows = []
        for folder, name, scope, plugin in [
            (".agents/skills", "abc", "user", None),
            (".codex/skills/.system", "img", "system", None),
            (".codex/plugins/cache/foo/skills", "foo:bar", "user", "foo@source"),
        ]:
            path = self.add(folder, name.split(":")[-1])
            rows.append(dict(name=name, path=str(path), scope=scope, pluginId=plugin,
                             description="draw a diagram", enabled=True))
        for enabled in [True, False, True]:
            for row in rows:
                row["enabled"] = enabled
            refresh(self.home, codex_rows=rows)
            for view in self.views:
                for row in rows:
                    self.assertEqual(f"**{row['name']}**" in view.read_text(encoding="utf-8"), enabled)
