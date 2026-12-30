<div align="center">

<img src="assets/banner.svg" alt="VersionSealFolio · Did every file get the new version?" width="100%">

**English** · [简体中文](README.zh-CN.md) · [Actions](https://github.com/llwwx/VersionSealFolio/actions/workflows/ci.yml)

</div>

**Check release versions across project files and literal Python module declarations without importing package code.**

[Quick start](#quick-start) · [Integration](#integration) · [Input and output](#input-and-output) · [CLI reference](#cli-reference) · [Development](#development)

## One-minute demo

The [project file](examples/demo.toml) says `1.2.3`, while [version.py](examples/version.py) still declares `1.2.2`. The checker finds the mismatch without importing the package.

From the checkout with Python 3.11 or later

```bash
python versionsealfolio.py examples/module.json --json
```

[Input](examples/module.json) → [Full report](examples/module.report.json) · `REVIEW` · exit `1`.

<details>
<summary>Inspect the JSON example</summary>

Input

```json
{"expected":"1.2.3","sources":[{"path":"demo.toml","kind":"pyproject"},{"path":"version.py","kind":"python_module"}]}
```

Reported `summary`

```json
{"sources":2,"mismatches":1}
```

</details>

<img src="assets/concept.svg" alt="demo.toml matches 1.2.3. The declaration in version.py still reads 1.2.2, one patch release behind." width="100%">

> Review version.py before packaging. The check reads its source and does not need to execute the package initializer.

## Which declarations can be read statically?

Choose `kind: "python_module"` for a file containing one top-level string assignment such as `__version__: str = "1.2.3"`. The parser inspects the syntax tree. It reports `missing_static_version` for computed values, conditional assignments and multiple writes. Syntax errors are invalid input. No Python statements in the file are executed.

An explicit binding such as `from other import __version__` or `def __version__(): ...` can replace that assignment and triggers review. A function-local variable, a class attribute or a comprehension loop variable with the same name leaves the module version intact. Writes declared `global __version__` count as module writes. The check does not resolve wildcard imports or runtime modifications.

Changelog scanning ignores fenced examples. Package JSON rejects duplicate keys, malformed roots and non-string version values. All versions are compared as exact strings. The report checks declarations and cannot determine which version a dynamic build would emit.

## Why VersionSealFolio?

- A changelog trails the package.
- A JSON manifest retains an old version.
- A dynamic version cannot be checked statically.

## How it works

Read pyproject.toml, package.json, Python modules and CHANGELOG.md paths from one manifest, compare explicit version strings to declared release version. Report missing/dynamic metadata and absent release heading.

## Quick start

Run the script directly from the checkout with **Python 3.11+**. The runtime uses only the standard library.

```bash
python versionsealfolio.py examples/clean.json
python -m pip install .
versionsealfolio examples/clean.json --json
```

The next command intentionally exits with code 1. Inspect the report to see why the example needs review.

```bash
versionsealfolio examples/flagged.json
```

<img src="assets/demo.svg" alt="VersionSealFolio terminal runs, clean.json exits 0 and flagged.json exits 1" width="100%">

## Integration

### A single change that triggers review

Modify the passing example in memory. The original file stays intact.

```python
import json
from pathlib import Path
from versionsealfolio import analyze

path = Path("examples/clean.json")
payload = json.loads(path.read_text(encoding="utf-8"))
assert analyze(payload, path.parent)["ok"]
payload["expected"] = "1.2.4"
report = analyze(payload, path.parent)
assert not report["ok"]
print(report["summary"])
```

Expected summary

```json
{
  "sources": 3,
  "mismatches": 3
}
```

### CI check

After installation, use a passing fixture for the job and save the JSON for inspection. Replace the path with your input to enforce the same check.

```bash
versionsealfolio examples/clean.json --json > report.json
```

## Input and output

expected version nonempty string; sources [{path,kind:pyproject/package_json/changelog/python_module}]. Changelog first version-like level-2 heading must match expected (## 1.2.3 or ## [1.2.3] - date).

The table describes [clean.json](examples/clean.json) and [flagged.json](examples/flagged.json). Counts in parentheses give collection sizes. A dash marks an omitted field.

| Input field | clean | flagged |
| --- | --- | --- |
| `expected` | `1.2.3` | `1.2.4` |
| `sources` | array (3) | array (3) |

The report contains `schema_version`, a boolean `ok`, measures in `summary` and supporting evidence in `details`.

| Summary field | clean | flagged |
| --- | --- | --- |
| `sources` | `3` | `3` |
| `mismatches` | `0` | `3` |

[clean.report.json](examples/clean.report.json) · [flagged.report.json](examples/flagged.report.json)

## CLI reference

```text
versionsealfolio [-h] [--version] [--json] input
```

Use `--json` for structured output, `--version` for the installed version and `-h` for help.

| Exit | Meaning |
| ---: | --- |
| 0 | The input passed the configured check. |
| 1 | A valid input needs review. Inspect `details`. |
| 2 | Usage or input error. Read stderr before retrying. |

## Scope and limits

Exact string matching, not full PEP 440 or SemVer equivalence. Dynamic pyproject version intentionally flagged; no package imports executed and no files modified.

## Reference

Static Python metadata follows the [pyproject.toml specification](https://packaging.python.org/en/latest/specifications/pyproject-toml/). This tool checks exact cross-file agreement rather than interpreting release tags.

## Development

<img src="assets/badges.svg" alt="Python 3.11+, standard library, v0.1.0, 0BSD" width="490">

The [workflow](.github/workflows/ci.yml) checks Python 3.11 and 3.12 on Linux, Windows and macOS. In a fresh environment, run these commands from the repository root in Bash.

```bash
python -m pip install build "ruff==0.17.8"
ruff check .
ruff format --check .
python -m build
python -m pip install dist/*.whl
python -m unittest discover -s tests -v
python tools/check_release.py
```

[Tests](tests/) · [Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md)

## License

[Zero-Clause BSD (0BSD)](LICENSE)
