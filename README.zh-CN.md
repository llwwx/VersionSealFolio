<div align="center">

<img src="assets/banner.zh-CN.svg" alt="VersionSealFolio · 实际 pyproject.toml、package.json、变更日志版本一致性" width="100%">

**实际 pyproject.toml、package.json、变更日志版本一致性**

<img src="assets/badges.zh-CN.svg" alt="Python 3.11+，零运行依赖，版本 0.1.0，Ruff 0.17.8，0BSD" height="22">

[English](README.md) · **简体中文** · [持续集成](https://github.com/llwwx/VersionSealFolio/actions/workflows/ci.yml)

[快速开始](#快速开始) · [集成示例](#集成示例) · [输入与输出](#输入与输出) · [命令行参考](#命令行参考) · [开发验证](#开发验证)

</div>

## 为什么用 VersionSealFolio

- 更新日志落后于软件包。
- JSON 清单保留旧版本。
- 动态版本无法静态核对。

<img src="assets/concept.zh-CN.svg" alt="通过与复核样例的字段对照 · mismatches" width="100%">

## 快速开始

在仓库根目录使用 **Python 3.11 或更高版本** 即可运行，只需标准库。

```bash
python versionsealfolio.py examples/clean.json
python -m pip install .
versionsealfolio examples/clean.json --json
```

下一条命令预期返回退出码 1。查看报告即可定位触发复核的原因。

```bash
versionsealfolio examples/flagged.json
```

<img src="assets/demo.zh-CN.svg" alt="VersionSealFolio 两组示例的终端输出及退出码 0 和 1" width="100%">

## 工作原理

expected 是非空版本字符串。sources 指定 path 及 pyproject、package_json 或 changelog 类型，日志读取首个版本形式的二级标题。

## 集成示例

### 只改一处，验证判定边界

在内存中修改通过检查的样例，观察判定如何改变。原文件保持不变。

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

预期摘要

```json
{
  "sources": 3,
  "mismatches": 3
}
```

### 持续集成检查

安装后可在流水线中运行通过样例并保存 JSON 报告。将输入路径换成自己的文件即可执行相同检查。

```bash
versionsealfolio examples/clean.json --json > report.json
```

## 输入与输出

输入为 UTF-8 JSON 对象。各字段的约束见上方工作原理。

下表列出 [clean.json](examples/clean.json) 和 [flagged.json](examples/flagged.json) 的字段。括号内为集合大小，横线表示该样例未提供此字段。

| 输入字段 | clean | flagged |
| --- | --- | --- |
| `expected` | `1.2.3` | `1.2.4` |
| `sources` | 数组 (3) | 数组 (3) |

报告包含版本 `schema_version`、布尔判定 `ok`、摘要 `summary` 和明细 `details`。以下为两份样例的实测摘要。

| 摘要字段 | clean | flagged |
| --- | --- | --- |
| `sources` | `3` | `3` |
| `mismatches` | `0` | `3` |

[clean.report.json](examples/clean.report.json) · [flagged.report.json](examples/flagged.report.json)

## 命令行参考

```text
versionsealfolio [-h] [--version] [--json] input
```

使用 `--json` 输出结构化报告，`--version` 查看版本，`-h` 显示帮助。

| 退出码 | 含义 |
| ---: | --- |
| 0 | 输入通过了所配置的检查。 |
| 1 | 输入有效，检查结果需要复核。请查看 `details`。 |
| 2 | 命令或输入有误。请查看标准错误流后再试。 |

## 适用范围与限制

逐字比较版本，不执行包代码，也不猜测动态版本。

## 开发验证

仓库的[工作流](.github/workflows/ci.yml)覆盖 Linux、Windows、macOS 和 Python 3.11、3.12。可在干净的环境中从仓库根目录用 Bash 复核。

```bash
python -m pip install build "ruff==0.17.8"
ruff check .
ruff format --check .
python -m build
python -m pip install dist/*.whl
python -m unittest discover -s tests -v
python tools/check_release.py
```

[测试](tests/) · [贡献指南](CONTRIBUTING.md) · [更新记录](CHANGELOG.md)

## 许可证

[Zero-Clause BSD (0BSD)](LICENSE)
