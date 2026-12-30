<div align="center">

<img src="assets/banner.zh-CN.svg" alt="VersionSealFolio · 版本号都更新了吗？" width="100%">

[English](README.md) · **简体中文** · [持续集成](https://github.com/llwwx/VersionSealFolio/actions/workflows/ci.yml)

</div>

**比对项目文件与 Python 模块字面量中的版本号，无需导入包即可找出发布前遗漏的声明。**

[快速开始](#快速开始) · [集成示例](#集成示例) · [输入与输出](#输入与输出) · [命令行参考](#命令行参考) · [开发验证](#开发验证)

## 一分钟试跑

[项目元数据](examples/demo.toml) 写的是 `1.2.3`，但 [version.py](examples/version.py) 还停留在 `1.2.2`。检查过程不导入包。

在仓库根目录用 Python 3.11 或更高版本运行

```bash
python versionsealfolio.py examples/module.json --json
```

[输入](examples/module.json) → [完整报告](examples/module.report.json)，`REVIEW`，退出码 `1`。

<details>
<summary>查看 JSON 示例</summary>

输入

```json
{"expected":"1.2.3","sources":[{"path":"demo.toml","kind":"pyproject"},{"path":"version.py","kind":"python_module"}]}
```

报告中的 `summary`

```json
{"sources":2,"mismatches":1}
```

</details>

<img src="assets/concept.zh-CN.svg" alt="demo.toml 与预期的 1.2.3 一致。version.py 的声明仍为 1.2.2，落后一个补丁版本。" width="100%">

> 打包前复核 version.py。检查器直接读取源码，无需运行包的初始化代码。

## 哪些版本声明可以静态读取？

为模块选择 `kind: "python_module"`。文件中应有唯一一条顶层字符串赋值，例如 `__version__: str = "1.2.3"`。程序只检查语法树。计算表达式、条件分支赋值及多次写入会标记为 `missing_static_version`，语法错误按输入无效处理。不会执行文件中的 Python 语句。

模块级的 `from other import __version__` 或 `def __version__(): ...` 等显式绑定可能覆盖版本声明，因此会触发复核。同名的函数局部变量、类属性和推导式循环变量不会影响模块版本。声明了 `global __version__` 后的写入计入模块作用域。工具不解析通配符导入或运行时修改。

扫描更新日志时跳过围栏示例。包的 JSON 文件拒绝重复键、非对象根节点和非字符串版本值。版本逐字比较。报告只核对声明，无法推断动态构建最终生成的版本。

## 为什么用 VersionSealFolio

- 更新日志落后于软件包。
- JSON 清单保留旧版本。
- 动态版本无法静态核对。

## 工作原理

按清单读取 `pyproject.toml`、`package.json`、Python 模块和 `CHANGELOG.md`，逐一核对预期版本。文件缺失、元数据为动态值或缺少版本标题都会出现在报告中。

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

<img src="assets/demo.zh-CN.svg" alt="VersionSealFolio 终端实录，clean.json 退出码 0，flagged.json 退出码 1" width="100%">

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

`expected` 是非空版本字符串。`sources` 的每项包含 `path` 和 `kind`，类型可选 `pyproject`、`package_json`、`changelog` 或 `python_module`。更新日志检查首个版本形式的二级标题，如 `## 1.2.3` 或 `## [1.2.3] - 日期`。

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

版本逐字比较，不按 PEP 440 或 SemVer 判断等价性。动态声明的 Python 包版本需要复核。检查过程不导入包，也不修改文件。

## 参考规范

Python 静态元数据遵循 [pyproject.toml 规范](https://packaging.python.org/en/latest/specifications/pyproject-toml/)。VersionSealFolio 逐字核对文件间的版本声明，不解析发布标签。

## 开发验证

<img src="assets/badges.zh-CN.svg" alt="Python 3.11+，仅用标准库，版本 0.1.0，0BSD" width="490">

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
