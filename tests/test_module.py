"""Regression cases for module."""

import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory

import versionsealfolio as tool

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


def load(name="module"):
    return json.loads((EXAMPLES / (name + ".json")).read_text(encoding="utf8"))


def check(**changes):
    return tool.analyze({**load(), **changes}, EXAMPLES)


class ModuleTest(unittest.TestCase):
    def test_example_and_cli(self):
        payload = load()
        expected = load("module.report")
        self.assertEqual(tool.analyze(payload, EXAMPLES), expected)
        self.assertEqual(payload, load())
        output = io.StringIO()
        with redirect_stdout(output):
            self.assertEqual(tool.main([str(EXAMPLES / "module.json"), "--json"]), 1)
        self.assertEqual(json.loads(output.getvalue()), expected)

    def test_unrepresentable_input(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "input.json"
            for invalid in ("1e999", "[" * 10000 + "0" + "]" * 10000):
                path.write_text(
                    json.dumps(load())[:-1] + ', "extra":' + invalid + "}", encoding="utf8"
                )
                stderr, stdout = io.StringIO(), io.StringIO()
                with redirect_stdout(stdout), redirect_stderr(stderr):
                    self.assertEqual(tool.main([str(path), "--json"]), 2)
                self.assertFalse(stdout.getvalue())
                self.assertIn("input error:", stderr.getvalue())

    def test_literal_without_import(self):
        for source in ('__version__="1.2.3"\nraise RuntimeError', '__version__: str="1.2.3"'):
            self.assertEqual(tool._module_version(source), "1.2.3")
        self.assertEqual(check()["details"]["sources"][1]["reason"], "version_mismatch")

    def test_dynamic_or_ambiguous(self):
        for text in (
            "__version__=get_version()",
            'if flag:\n __version__="1"',
            '__version__="1"\n__version__="2"',
            '__version__="1"\ndel __version__',
            "__version__=42",
        ):
            self.assertIsNone(tool._module_version(text))
        with self.assertRaisesRegex(ValueError, "syntax"):
            tool._module_version("if broken")

    def test_changelog_ignores_examples(self):
        text = "~~~~markdown\n## 9.9.9\n~~~\n## 8.8.8\n~~~~\n## [Unreleased]\n## [v1.2.3] - date"
        self.assertEqual(tool._changelog_version(text), "1.2.3")

    def test_strict_metadata(self):
        for bad in ("[]", '{"version":2}', '{"version":"1","version":"2"}', '{"meta":Infinity}'):
            with self.assertRaises(ValueError):
                tool._version("package_json", bad)
        with self.assertRaises(ValueError):
            tool._version("pyproject", 'project = "x"')
