from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import junit_delta as delta


class Shards(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.base = self.root / "base"
        self.head = self.root / "head"
        self.base.mkdir()
        self.head.mkdir()

    def write(self, path, name, marker=""):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f'<testsuite><testcase name="{name}">{marker}</testcase></testsuite>',
                        encoding="utf-8")
        return path

    def test_resharding(self):
        self.write(self.base / "a.xml", "a")
        self.write(self.base / "b.xml", "b")
        self.write(self.head / "other" / "2.XML", "a")
        self.write(self.head / "1.xml", "b")
        (self.head / "notes.txt").write_text("ignored")
        self.assertEqual(delta.read_report(self.base), delta.read_report(self.head))

    def test_same_name_conflict(self):
        self.write(self.head / "a.xml", "one", "<failure/>")
        self.write(self.head / "b.xml", "one")
        with self.assertRaisesRegex(ValueError, r"a\.xml.*b\.xml"):
            delta.read_report(self.head)

    def test_empty_directory(self):
        with self.assertRaisesRegex(ValueError, "no testcases"):
            delta.read_report(self.base)

    def test_zero_test_shard(self):
        (self.head / "empty.xml").write_text("<testsuite/>")
        self.write(self.head / "valid.xml", "ok")
        self.assertEqual(len(delta.read_report(self.head)), 1)

    def test_bad_shard(self):
        self.write(self.head / "valid.xml", "ok")
        (self.head / "broken.xml").write_text("<")
        with self.assertRaisesRegex(ValueError, "broken.xml"):
            delta.read_report(self.head)

    def test_budget(self):
        file = self.write(self.head / "a.xml", "a")
        self.write(self.head / "b.xml", "b")
        with patch.object(delta, "LIMIT", file.stat().st_size):
            self.assertEqual(len(delta.read_report(file)), 1)
            with self.assertRaisesRegex(ValueError, "exceeds"):
                delta.read_report(self.head)

    def test_cli_utf8(self):
        file = self.write(self.base / "base.xml", "中文")
        self.write(self.head / "a.xml", "中文", "<error/>")
        run = subprocess.run([sys.executable, "-m", "junit_delta", file, self.head],
                             capture_output=True)
        self.assertEqual(run.returncode, 1)
        self.assertIn("中文", run.stdout.decode("utf-8"))

    def test_transitions(self):
        key = ("suite", "case")
        states = [None, "passed", "failed", "error", "skipped"]
        expected = [
            [None, "added", "regression", "regression", "newly skipped"],
            ["missing", None, "regression", "regression", "newly skipped"],
            ["missing", "fixed", "persistent", "persistent", "newly skipped"],
            ["missing", "fixed", "persistent", "persistent", "newly skipped"],
            ["missing", "resumed", "regression", "regression", None],
        ]
        for old, row in zip(states, expected):
            for new, kind in zip(states, row):
                with self.subTest(old=old, new=new):
                    result = delta.compare({key: old} if old else {}, {key: new} if new else {})
                    self.assertEqual([r["kind"] for r in result["changes"]], [kind] if kind else [])
