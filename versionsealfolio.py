"""Local-first project analysis and CLI."""

from __future__ import annotations

import argparse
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


def _constant(value):
    raise ValueError(f"invalid JSON constant: {value}")


PROJECT = "VersionSealFolio"
TAGLINE = "Check static version metadata across Python, npm and changelog."


def analyze(data, base_dir):
    import re
    import tomllib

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
            or kind not in ("pyproject", "package_json", "changelog")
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
            if kind == "pyproject":
                value = tomllib.loads(txt).get("project", {}).get("version")
            elif kind == "package_json":
                value = json.loads(txt).get("version")
            else:
                m = re.search(r"^##\s+\[?v?([0-9]+\.[0-9]+[^\s\]]*)\]?(?:\s|$)", txt, re.M)
                value = m.group(1) if m else None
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
        )
        if not isinstance(data, dict):
            raise ValueError("input must be JSON object")
        result = analyze(data, ns.input.parent)
        rendered = json.dumps(result, ensure_ascii=True, allow_nan=False, indent=2)
    except (ValueError, KeyError, TypeError, OverflowError, OSError) as exc:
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
