# F-05 静态质量门禁验收

## 收尾验收，2026-11-29

当前结论 `PARTIALLY FIXED`。代码门禁通过。GitHub 的 `main` 和候选分支 API 均返回 `protected=false`，Rulesets 列表为空。拥有写权限的身份可以修改工作流或直接推送，因此仓库级强制执行仍待所有者配置。

基线 `ccea6f7`，代码候选 `096d2f7cd7db225da5cb78dd31c523006cbfa6b0`。`pyproject.toml` 移除静默导入，对全部 26 个顶层模块检查函数体，JSON Schema 采用固定版本 stub。类型修复涉及 `compact_api.py`、`concept_reader.py`、`contracts.py`、`search_engine.py`，并清理 `notifications.py` 中唯一一个无调用方且引用缺失模块的辅助函数。动态参数和 Windows 专属类型路径仍有静态盲区。新增 E72 及 Bugbear 规则覆盖裸 except、无效断言等。强制格式化会造成与本阶段无关的历史格式改动。

`scripts/check_branch_coverage.py` 核对布尔标记、整数计数、非零分母、各文件与总计的一致性，并要求维护中的顶层生产文件全部出现。测试真实覆盖率低于门槛、恢复通过、缺失及损坏报告、错误标记、遗漏生产文件等路径。基线 Windows 为 776/1112，候选为 794/1132（70.14%），保留 69% 门槛。基线 `course_language.py` 为 0/28，`context.py` 为 68/138，`sync.py` 为 111/164，说明总体门槛允许个别模块覆盖偏低。后续应优先补直接可测的语言冲突及事务异常分支。

候选在 Windows 11、CPython 3.14.7 干净检出运行 `pytest -q -ra --cov=. --cov-report=json`，336/0/6。跳过为四项符号链接权限、一项 WOF 和一次真实复用采样。两个专项测试文件共 23/0/0；独立门禁 14/0/0。`ruff check .`、`mypy`、覆盖率检查、`git diff --check` 成功。`pip_audit --path` 检查本机隔离环境，返回无已知漏洞。本地 JUnit 和依赖报告位于 `.release-audit/v024/close-full.xml`、`.release-audit/v024/close-audit.json`。

[候选 Actions Run 46267440720](https://github.com/grard4/algorithm-learning-mcp/actions/runs/46267440720) 已核对各矩阵产物。`static` 和 `dependencies` 成功。普通分支推送的 `release-eligibility` 和 `publish` 均跳过。

| 主套件通过/失败/跳过 | 3.11 | 3.12 | 3.13 | 3.14 |
| --- | --- | --- | --- | --- |
| Windows | 340/0/2 | 340/0/2 | 340/0/2 | 340/0/2 |
| Ubuntu | 338/0/4 | 338/0/4 | 338/0/4 | 338/0/4 |
| macOS | 337/0/5 | 337/0/5 | 337/0/5 | 337/0/5 |

每格独立门禁 14/0/0。Windows 跳过 WOF 和复用，Ubuntu 跳过 Windows 专属用例，macOS 另跳过复用样本。

## 上一轮记录

`FIXED`，适用于当前规则集和下述类型检查范围。2026-11-29，分支 `fix/v024-f01-f02`，基线 `918b6a8`，验收提交 `ccea6f74f43622cbfc3b4f1fd42f911db3a43754`。

## 基线与决策

旧 CI 在 12 个环境分别运行 `ruff check --select E9,F63,F7,F82 .`、编译和 pytest-cov 行覆盖率统计。项目没有专用类型检查配置。对干净基线使用 Windows 11、CPython 3.14.7 和 `pytest --cov=. --cov-branch`，覆盖 2229/2655 行（83.95%），764/1094 个分支（69.84%）。本机原始 JSON 在 `.release-audit/v024/f05-baseline.json`。

Ruff 0.17.6 默认扫描的初步审计得到 282 条诊断，涉及导入排序、集合写法、嵌套上下文、未使用的变量等。基线逐行列表在 `.release-audit/v024/f05-ruff-baseline.txt`。项目门禁选择全部 Pyflakes、E9 和九项 Bugbear 正确性规则，覆盖所有维护中的 Python 源码、测试和工具。首轮 17 条诊断包括 14 个未用导入、两个未用赋值和一个循环闭包绑定。已修复全部 17 条。历史证据副本和临时审计目录保留原样。格式和其他风格规则留待单独评审。

mypy 与现有 Python 依赖使用同一环境，能逐模块提高严格度。Pyright 同样支持渐进式检查，引入它会增加第二套环境配置。本轮选择固定版本 mypy。九模块试跑得到 22 条诊断，修订容器标注、平台类型分支和参数收窄。`check_untyped_defs` 检查九个模块的函数体，Zstd 解析器另外强制函数签名。Linux 类型模型、未标注参数的动态类型和 `follow_imports=silent` 限制了证明范围。后续优先标注文件系统、数据库边界的公共函数，再扩展到其他生产模块。

主要修改为 `pyproject.toml`、`.coveragerc`、`requirements-quality.txt`、`.github/workflows/quality.yml`、`scripts/check_branch_coverage.py`、`tests/test_quality_gates.py`。行为保持性调整和具体文件见 `git diff --name-only 918b6a8 ccea6f7`。CI 单独在 Ubuntu/Python 3.12 运行 lint 和类型检查。全部 12 组矩阵分别强制检查纯分支比例，阈值 69%，使用未舍入的分子与分母。基线至最终样本存在小幅波动，门槛允许高于 69% 区间内的回落。

## 验证

Windows 干净检出实测日志如下。

```text
python -m ruff check .
All checks passed!
python -m mypy
Success: no issues found in 9 source files
python scripts/check_branch_coverage.py coverage.json
branches 776/1112 = 69.78% (minimum 69%)
```

`tests/test_quality_gates.py` 在临时目录实际触发 Ruff F401 和 mypy assignment 错误，再恢复代码并要求成功。另用 coverage.py 实测仅运行一个分支时返回失败，执行另一分支后恢复通过。与六个签名用例合计 9/0/0。Windows `python -m pytest -q -ra --cov=. --cov-report=json:coverage.json` 为 322/0/6，独立门禁 `python -m pytest -q scripts/gate_checks/test_independent_gate.py` 为 14/0/0。F-01 至 F-04 七文件定向回归为 99/0/6。数字顺序为通过、失败、跳过。本机四项缺符号链接权限，一项缺 WOF 标签，一项未采样到身份复用。

| CI | Python 3.11 | Python 3.12 | Python 3.13 | Python 3.14 |
| --- | --- | --- | --- | --- |
| Windows | 326/0/2 | 326/0/2 | 326/0/2 | 326/0/2 |
| Ubuntu | 324/0/4 | 324/0/4 | 324/0/4 | 324/0/4 |
| macOS | 323/0/5 | 323/0/5 | 323/0/5 | 323/0/5 |

每个环境独立门禁 14/0/0。Windows 跳过 WOF 和身份复用，Ubuntu 跳过四项 Windows 专属测试，macOS 另外跳过真实复用。`static`、`dependencies` 和 12 个矩阵任务成功。`results-*` 中包含主套件、独立门禁 JUnit、覆盖率 JSON/XML 及探针产物。本机 JUnit 位于 `.release-audit/v024/f05-{full,independent}.xml`。本机候选覆盖率在 `.release-audit/f05-final/coverage.json`。[CI Run 46265201192](https://github.com/grard4/algorithm-learning-mcp/actions/runs/46265201192)
