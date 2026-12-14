# junit-delta-review 中文指南

[English](README.md) · [更新记录](CHANGELOG.md)

合并请求前后都报两个错误，能直接合并吗？如果修好一个旧问题的同时又引入一个新问题，只看总数就会漏掉它。这个工具按用例比较两次 JUnit XML 报告，在本地生成 Markdown 或 JSON。运行需要 Python 3.10 及以上版本，无需联网或 API 密钥。

## 用自带报告试一次

下载并解压源码，在项目根目录运行

```sh
python junit_delta.py examples/base.xml examples/head.xml
```

| 用例 | 旧结果 | 新结果 | 分类 |
|---|---|---|---|
| Cache.cold | 通过 | 失败 | 新增失败 regression |
| Cache.warm | 失败 | 通过 | 已修复 fixed |
| Store.save | 错误 | 失败 | 持续失败 persistent |
| Store.load | 通过 | 跳过 | 新增跳过 newly skipped |

示例故意包含新增失败，所以程序返回 1。运行 `python -m pip install .` 后也可用 `junit-delta` 代替 `python junit_delta.py`。

## 比较并行测试结果

将基准版本和待审版本的报告分别放入两个干净的目录，保持测试范围一致。每次比较同一平台和配置。

```sh
junit-delta reports/main reports/pr --strict
junit-delta reports/main reports/pr --json > changes.json
```

目录会递归读取所有 XML 文件，扩展名不区分大小写。每侧总计最多 32 MiB，允许部分分片为空。用例由 classname 和 name 共同标识，分片位置变化不影响比较。遇到重复标识时请检查是否混入了重试记录或多个平台的结果。重命名会表现为旧用例消失、新用例出现。

| 退出码 | 如何处理 |
|---|---|
| 0 | 没有触发阻断条件。仍需关注持续失败。 |
| 1 | 有新增失败或错误。开启 --strict 后，缺失和新增跳过也会阻断。 |
| 2 | 检查参数、XML 格式、大小、用例重复或报告为空等问题。 |

Markdown 每类默认展示 20 条，可用 `--limit 5` 调整。JSON 保留所有变化和持续失败。输出会显示用例名和类名，公开前请检查是否包含隐私信息。

## 复现实验与反馈

运行 `python -m unittest -v` 做单元测试。另装 pytest 后运行 `python examples/pytest_demo.py`，脚本会在临时目录实际运行四次 pytest，检查一项修复和一项新增失败，验证成功返回 0。

欢迎在 [Issues](https://github.com/internetducker/junit-delta-review/issues) 提交脱敏后的最小报告、测试框架版本、预期结果和实际结果。涉及敏感信息时请先阅读 [安全说明](SECURITY.md)。
