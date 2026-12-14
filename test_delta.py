import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest

from junit_delta import main, read_report, compare, markdown


class DeltaTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "report.xml"

    def parse(self, text):
        self.path.write_text(text, encoding="utf-8")
        return read_report(self.path)

    def run_cli(self, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            code = main(list(map(str, args)))
        return code, out.getvalue()

    def test_example(self):
        code, out = self.run_cli("examples/base.xml", "examples/head.xml", "--json")
        self.assertEqual(code, 1)
        self.assertNotIn("private log", out)
        self.assertEqual([r["kind"] for r in json.loads(out)["changes"]],
                         ["regression", "fixed", "newly skipped", "persistent"])

    def test_persistent(self):
        self.assertEqual(self.run_cli("examples/base.xml", "examples/base.xml")[0], 0)

    def test_missing(self):
        self.parse('<testsuite><testcase classname="Cache" name="cold"/></testsuite>')
        self.assertEqual(self.run_cli("examples/base.xml", self.path)[0], 0)
        code, out = self.run_cli("examples/base.xml", self.path, "--strict", "--limit", 1)
        self.assertEqual(code, 1)
        self.assertIn("Missing (3)", out)
        self.assertIn("2 more", out)
        self.assertNotIn("Fixed", out)

    def test_namespace(self):
        self.assertEqual(self.parse('<testsuite xmlns="urn:test"><testcase name="测"><error/></testcase></testsuite>'),
                         {("", "测"): "error"})

    def test_duplicate(self):
        with self.assertRaisesRegex(ValueError, "duplicate"):
            self.parse('<testsuite><testcase name="a"/><testcase name="a"/></testsuite>')

    def test_invalid(self):
        for xml in ["<", "<other/>", "<testsuite/>", "<testsuite><testcase/></testsuite>",
                    '<!DOCTYPE testsuite><testsuite><testcase name="x"/></testsuite>']:
            with self.subTest(xml=xml):
                self.path.write_text(xml, encoding="utf-8")
                self.assertEqual(self.run_cli(self.path, self.path)[0], 2)

    def test_escape(self):
        out = markdown(compare({}, {("", "x|<img>@team"): "failed"}), 1)
        for marker in ["<img>", "@team", "x|"]:
            self.assertNotIn(marker, out)

    def test_new_failure(self):
        self.assertEqual(compare({}, {("", "x"): "error"})["changes"][0]["kind"], "regression")

    def test_resume(self):
        key = ("", "x")
        self.assertEqual(compare({key: "skipped"}, {key: "passed"})["changes"][0]["kind"], "resumed")

    def test_skip_gate(self):
        self.parse('<testsuite><testcase name="x"/></testsuite>')
        head = self.path.with_name("skip.xml")
        head.write_text('<testsuite><testcase name="x"><skipped/></testcase></testsuite>')
        self.assertEqual(self.run_cli(self.path, head, "--strict")[0], 1)
        self.assertEqual(self.run_cli(self.path, head)[0], 0)
