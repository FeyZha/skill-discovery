"""Exercise the standalone demonstration without site packages or a user profile."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


class DemoTest(unittest.TestCase):
    def run_isolated(self, *args):
        source = Path(__file__).resolve().parents[1] / "tools" / "demo.py"
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            script = root / "demo.py"
            script.write_bytes(source.read_bytes())
            profile = root / "absent-profile"
            env = dict(os.environ, HOME=str(profile), USERPROFILE=str(profile), CODEX_HOME=str(profile))
            result = subprocess.run(
                [sys.executable, "-I", "-S", "-B", "-X", "utf8", script.name, *args],
                cwd=root, env=env, stdin=subprocess.DEVNULL, capture_output=True,
                encoding="utf-8", check=True, timeout=10,
            )
            self.assertEqual(list(root.iterdir()), [script])
            self.assertEqual(script.read_bytes(), source.read_bytes())
            self.assertEqual(result.stderr, "")
        return result.stdout

    def test_synthetic_demo_runs_alone_and_leaves_no_files(self):
        output = self.run_isolated()
        self.assertIn("离线合成演示", output)
        self.assertIn("不调用模型", output)
        self.assertIn("不读取本机技能", output)
        self.assertEqual(output.count("不用技能，直接回答"), 2)
        self.assertEqual(output.count("看看其他方案"), 2)
        first, second = output.split("小周装了")
        second, direct = second.split("小夏没有匹配的技能")
        self.assertRegex(first, r"1\. .*四人份.*数量.*demo-picnic-list")
        self.assertNotIn("demo-split-bill", first)
        self.assertRegex(second, r"1\. .*野餐开销.*还你多少钱.*demo-split-bill")
        self.assertNotIn("demo-picnic-list", second)
        self.assertIn("总费用除以四", direct)
        self.assertNotIn("demo-", direct)
        self.assertNotIn("推荐）", direct)

    def test_english_demo_runs_alone_and_explains_the_fixed_example(self):
        output = self.run_isolated("--lang", "en")
        self.assertTrue(output.isascii())
        self.assertIn("fixed example", output)
        self.assertIn("doesn't scan your skills", output)
        self.assertIn("call a model", output)
        self.assertEqual(output.count("Continue without a skill"), 2)
        self.assertEqual(output.count("See other options"), 2)
        self.assertRegex(output, r"1\. .*shopping list.*four.*demo-picnic-list")
        self.assertRegex(output, r"1\. .*receipts.*owes you.*demo-split-bill")
        self.assertIn("no matching skill", output)
        self.assertIn("Divide the total by four", output)
        self.assertIn("your installed skills", output)
        self.assertIn("after you choose", output)
