# VersionSealFolio

**Check static version metadata across Python, npm and changelog.**

![Actual fixture results](assets/demo.svg)

[中文说明](README.zh-CN.md) · [Input examples](examples/) · [Tests](tests/) · [License](LICENSE)

## Why

Read actual pyproject.toml, package.json and CHANGELOG.md paths from one manifest, compare explicit version strings to declared release version. Report missing/dynamic metadata and absent release heading.

## Quick start

Python 3.11+, no runtime dependencies, GPU, API keys, or network calls.

```bash
python -m pip install .
versionsealfolio examples/clean.json
versionsealfolio examples/flagged.json --json
```

Or run without installing: `python versionsealfolio.py examples/clean.json`.

## Input contract

expected version nonempty string; sources [{path,kind:pyproject/package_json/changelog}]. Changelog first version-like level-2 heading must match expected (## 1.2.3 or ## [1.2.3] - date). See [clean](examples/clean.json) and [flagged](examples/flagged.json).
The analysis API returns a JSON-serializable report with `schema_version`, `ok`, `summary`, and `details`.

```python
import json
from pathlib import Path
from versionsealfolio import analyze

path = Path("examples/clean.json")
result = analyze(json.loads(path.read_text(encoding="utf-8")), path.parent)
print(result["summary"])
```

## Real outputs (synthetic inputs)

### Clean fixture

```text
sources: 3
mismatches: 0
exit: 0
```
### Flagged fixture

```text
sources: 3
mismatches: 3
exit: 1
```


Exit codes: **0** means policy passed, **1** means valid input flagged a policy failure, **2** means invalid input.
Use `--json` for automation; reports are also committed in `examples/`.

## Limits

Exact string matching, not full PEP 440 or SemVer equivalence. Dynamic pyproject version intentionally flagged; no package imports executed and no files modified.

## Development

```bash
python -m unittest discover -s tests -v
python -m pip install build
python -m build
```

The workflow tests Linux, Windows, and macOS after installing a built wheel. See [CONTRIBUTING](CONTRIBUTING.md).
No remote services or physical devices are required. Licensed 0BSD.

## Reference

Static Python metadata follows the [pyproject.toml specification](https://packaging.python.org/en/latest/specifications/pyproject-toml/). This tool checks exact cross-file agreement rather than interpreting release tags.
