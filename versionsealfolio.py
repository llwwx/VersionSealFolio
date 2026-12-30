"""Check static version metadata across Python, npm and changelog."""

from __future__ import annotations

import argparse
import ast
import json
import math
import sys
from pathlib import Path

__version__ = "0.1.0"


def num(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError("expected finite number")
    return float(value)


def integer(value, lo, hi):
    if isinstance(value, bool) or not isinstance(value, int) or not lo <= value <= hi:
        raise ValueError(f"expected integer between {lo} and {hi}")
    return value


def rows(data, key):
    value = data[key]
    if not isinstance(value, list) or any(not isinstance(row, dict) for row in value):
        raise ValueError(f"{key} must be a list of objects")
    return value


def report(ok, summary, details):
    return {"schema_version": 1, "ok": bool(ok), "summary": summary, "details": details}


def _object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _finite_float(value):
    parsed = float(value)
    if not math.isfinite(parsed):
        raise ValueError(f"number out of range: {value}")
    return parsed


def _constant(value):
    raise ValueError(f"invalid JSON constant: {value}")


PROJECT = "VersionSealFolio"
TAGLINE = "Check static version metadata across Python, npm and changelog."


class _VersionBindings(ast.NodeVisitor):
    """Collect explicit writes to the module name, including non-Name AST nodes."""

    def __init__(self):
        self.writes = []
        self.module_scope = True

    def _record(self, node, name):
        if self.module_scope and name == "__version__":
            self.writes.append(node)

    def visit_Name(self, node):
        if isinstance(node.ctx, (ast.Store, ast.Del)):
            self._record(node, node.id)

    def visit_alias(self, node):
        # Without "as", import pkg.sub binds pkg.
        self._record(node, node.asname or node.name.partition(".")[0])

    def visit_Global(self, node):
        if "__version__" in node.names:
            self.module_scope = True

    def _definition(self, node):
        self._record(node, node.name)
        # Defaults, decorators and class bases are in the enclosing scope.
        for child in ast.iter_child_nodes(node):
            if not isinstance(child, ast.stmt):
                self.visit(child)
        outer = self.module_scope
        self.module_scope = False
        for statement in node.body:
            self.visit(statement)
        self.module_scope = outer

    visit_FunctionDef = visit_AsyncFunctionDef = visit_ClassDef = _definition

    def visit_Lambda(self, node):
        self.visit(node.args)

    def visit_comprehension(self, node):
        # Loop targets stay local. Assignment expressions can bind outside.
        self.visit(node.iter)
        for test in node.ifs:
            self.visit(test)

    def generic_visit(self, node):
        if isinstance(node, (ast.ExceptHandler, ast.MatchAs, ast.MatchStar)):
            self._record(node, node.name)
        elif isinstance(node, ast.MatchMapping):
            self._record(node, node.rest)
        super().generic_visit(node)


def _module_version(source):
    """Accept a single direct literal assignment. Never import or evaluate the file."""
    try:
        tree = ast.parse(source)
    except SyntaxError as exc:
        raise ValueError(f"invalid Python syntax at line {exc.lineno}") from exc
    bindings = _VersionBindings()
    bindings.visit(tree)
    writes = bindings.writes
    if len(writes) != 1:
        return None
    for statement in tree.body:
        if isinstance(statement, ast.Assign) and statement.targets == writes:
            value = statement.value
        elif isinstance(statement, ast.AnnAssign) and statement.target is writes[0]:
            value = statement.value
        else:
            continue
        if isinstance(value, ast.Constant) and isinstance(value.value, str):
            return value.value
    return None


def _changelog_version(text):
    """Skip fenced examples that contain version-like headings."""
    import re

    marker = None
    for line in text.splitlines():
        if marker is not None:
            stripped = line.strip()
            if len(stripped) >= len(marker) and not stripped.strip(marker[0]):
                marker = None
            continue
        opening = re.match(r"^ {0,3}(\x60{3,}|~{3,})", line)
        if opening:
            marker = opening[1]
            continue
        found = re.match(r"^ {0,3}##[ \t]+\[?v?([0-9]+\.[0-9]+[^\s\]]*)\]?(?:\s|$)", line)
        if found:
            return found[1]
    return None


def _version(kind, text):
    import tomllib

    if kind == "changelog":
        return _changelog_version(text)
    if kind == "python_module":
        return _module_version(text)
    if kind == "pyproject":
        metadata = tomllib.loads(text).get("project", {})
    else:
        metadata = json.loads(
            text, object_pairs_hook=_object, parse_constant=_constant, parse_float=_finite_float
        )
    if not isinstance(metadata, dict):
        raise ValueError(f"{kind} metadata must be an object")
    value = metadata.get("version")
    if value is not None and not isinstance(value, str):
        raise ValueError(f"{kind} version must be a string")
    return value


def analyze(data, base_dir):
    expected = data["expected"]
    if not isinstance(expected, str) or not expected:
        raise ValueError("invalid expected version")
    base = base_dir.resolve()
    seen = set()
    out = []
    bad = 0
    for r in rows(data, "sources"):
        p = r["path"]
        kind = r["kind"]
        if (
            not isinstance(p, str)
            or not p
            or p in seen
            or any(x in p for x in ("\\", ":"))
            or any(x in ("", ".", "..") for x in p.split("/"))
            or kind not in ("pyproject", "package_json", "changelog", "python_module")
        ):
            raise ValueError("invalid source")
        seen.add(p)
        path = (base / p).resolve()
        if not path.is_relative_to(base):
            raise ValueError("unsafe path")
        reason = None
        value = None
        if not path.is_file():
            reason = "missing"
        elif path.stat().st_size > 2_000_000:
            raise ValueError("source too large")
        else:
            txt = path.read_text(encoding="utf-8-sig")
            value = _version(kind, txt)
            if value is None:
                reason = "missing_static_version"
            elif value != expected:
                reason = "version_mismatch"
        bad += reason is not None
        out.append({"path": p, "kind": kind, "version": value, "reason": reason})
    if not out:
        raise ValueError("need version sources")
    return report(
        not bad, {"sources": len(out), "mismatches": bad}, {"expected": expected, "sources": out}
    )


def main(argv=None):
    parser = argparse.ArgumentParser(description=TAGLINE)
    parser.add_argument("--version", action="version", version=__version__)
    parser.add_argument("input", type=Path, help="UTF-8 JSON input")
    parser.add_argument("--json", action="store_true", help="machine-readable JSON")
    ns = parser.parse_args(argv)
    try:
        data = json.loads(
            ns.input.read_text(encoding="utf-8"),
            object_pairs_hook=_object,
            parse_constant=_constant,
            parse_float=_finite_float,
        )
        if not isinstance(data, dict):
            raise ValueError("input must be JSON object")
        result = analyze(data, ns.input.parent)
        rendered = json.dumps(result, ensure_ascii=True, allow_nan=False, indent=2)
    except (ValueError, KeyError, TypeError, ArithmeticError, OSError, RecursionError) as exc:
        print(f"input error: {exc}", file=sys.stderr)
        return 2
    if ns.json:
        print(rendered)
    else:
        print(f"{PROJECT}  |  {'PASS' if result['ok'] else 'REVIEW'}")
        for key, val in result["summary"].items():
            print(f"  {key:<26} {val}")
        print("  use --json for diagnostic details")
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
