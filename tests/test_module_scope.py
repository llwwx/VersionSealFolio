"""Scope-aware checks for Python version declarations, without importing the source."""

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from versionsealfolio import _module_version, analyze

DECLARATION = '__version__: str = "1.2.3"\n'


class ModuleScopeTest(unittest.TestCase):
    def test_imports_bind_the_local_spelling(self):
        for source in (
            "from other import __version__",
            "from .other import value as __version__",
            "import other as __version__",
            "import __version__.tools",
        ):
            with self.subTest(source=source):
                self.assertIsNone(_module_version(DECLARATION + source))
                self.assertIsNone(_module_version(source + "\n" + DECLARATION))
        alias = "from other import __version__ as dependency_version"
        self.assertEqual(_module_version(DECLARATION + alias), "1.2.3")

    def test_named_definitions_and_conditional_bindings(self):
        for source in (
            "def __version__(): pass",
            "async def __version__(): pass",
            "class __version__: pass",
            "if enabled:\n    from other import __version__",
            "try:\n    call()\nexcept Exception as __version__:\n    pass",
            "match payload:\n    case {'key': __version__}: pass",
            "match payload:\n    case {**__version__}: pass",
        ):
            with self.subTest(source=source):
                self.assertIsNone(_module_version(DECLARATION + source))

    def test_local_bindings_do_not_mask_module_version(self):
        for source in (
            "def helper():\n    __version__ = 'local'",
            "async def helper():\n    from other import __version__",
            "class Tool:\n    __version__ = 'separate'",
            "mapping = {__version__: 1 for __version__ in names}",
            "helper = lambda: (__version__ := 'local')",
            "def helper():\n    global __version__\n    return __version__",
        ):
            with self.subTest(source=source):
                self.assertEqual(_module_version(DECLARATION + source), "1.2.3")
                self.assertIsNone(_module_version(source))

    def test_writes_in_enclosing_scope_remain_ambiguous(self):
        for source in (
            "def helper():\n    global __version__\n    __version__ = 'changed'",
            "def helper(x=(__version__ := 'default')): pass",
            "items = [(__version__ := name) for name in versions]",
            "class Tool:\n    def reset():\n        global __version__\n        del __version__",
        ):
            with self.subTest(source=source):
                self.assertIsNone(_module_version(DECLARATION + source))

    def test_report_identifies_only_the_rebound_source(self):
        with TemporaryDirectory() as tmp:
            base = Path(tmp)
            for path, extra in (
                ("one.py", "def helper():\n    __version__ = 'local'"),
                ("two.py", "from unavailable_dependency import __version__"),
            ):
                (base / path).write_text(
                    DECLARATION + extra + "\nraise RuntimeError", encoding="utf8"
                )
            result = analyze(
                {
                    "expected": "1.2.3",
                    "sources": [{"path": p, "kind": "python_module"} for p in ("one.py", "two.py")],
                },
                base,
            )
            self.assertEqual(result["summary"], {"sources": 2, "mismatches": 1})
            left, right = result["details"]["sources"]
            self.assertEqual((left["version"], left["reason"]), ("1.2.3", None))
            self.assertEqual((right["version"], right["reason"]), (None, "missing_static_version"))
