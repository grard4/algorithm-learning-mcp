# F-01 / F-02 剩余问题验收

2026-11-29。分支 `fix/v024-f01-f02`，基线 `dd3d21ae8f5e30f06dd5625ca529a52781d0951c`，最终代码提交 `83cc9fa632376e8133a1d2d5a9cae74bffaeada2`。交付 HEAD 为随后仅加入本报告的提交，可通过 `git log -1 --format=%H -- docs/evidence/f01_f02_remaining_fixes/REMEDIATION_REPORT.md` 精确定位。发布状态留待人工审核。

| 项目 | 结论 | 根因与修复证据 |
| --- | --- | --- |
| F01-01 | FIXED | 原确认值只覆盖根观测。现绑定受支持文件和目录数、相对路径组件、设备与 inode 的身份摘要、可用代际和出生时间以及弱身份标记。路径排序后生成摘要。确认阶段及发布前复算，后续恢复使用已确认收据。真实增删、同名替换、空目录增改均拒绝旧令牌 |
| F01-02 | FIXED | 原真实复用测试仅断言没有登记。新断言要求可见代际差异导致 `INVALID_DISCOVERY_BOUNDARY`，弱观测相同且命中历史记录时必须报告 `RECONFIRM_REQUIRED` 和命中数量。两个根分别进行了碰撞注入。Ubuntu 的四份独立 JUnit 记录均显示真实复用用例执行成功 |
| F01-03 | FIXED | 原迁移逐项过滤无效记录。现在解析完整旧结构，返回有效、无效、缺失及重复计数，拒绝无效快照并保留原始字节。真实 v1/v2 格式、修正后重试、并发确认、中断及后续新增文件恢复均有验证 |
| F02-01 | FIXED | 基线遗漏旧式注释字段。沿用已有未提交修复，正文和注释分别解析。真实文件和独立 stdio MCP 客户端验证了英文正文配法语注释、中文正文配英文注释、仅指定正文或注释以及当次覆盖 |
| F02-02 | FIXED | 原实现遇到多个不同有效值时会忽略整个字段。现在两种字段的冲突返回 `LANGUAGE_CONFLICT`，仅有无法识别的声明返回 `UNRESOLVED_LANGUAGE`。同义重复合并，一个有效值伴随未知值时采用有效值。更高优先级声明能够明确解决对应字段 |

## 验证结果

首次在实现修改前运行新增快照用例和扩充的语言协议用例，14 项按预期失败。修复后依次验收确认令牌（6/0/0）、身份验证（6/0/1）、迁移（11/0/0）和语言协议及关联回归（11/0/0）。定向结果包含已有回归，数字顺序为通过、失败、跳过。

本机 Windows、CPython 3.14.7，代码提交后运行 `python -m pytest -q -ra --tb=short --junitxml=.release-audit/v024/remaining-full.xml`，295/0/6。另运行 `python -m pytest -q scripts/gate_checks/test_independent_gate.py`，14/0/0。跳过项为四项符号链接创建权限限制、一项 WOF 标签不可用和一项 1,024 次采样内未观察到复用。

逐一读取代码提交的 12 份主套件及独立门禁 JUnit。每个矩阵单元的独立门禁均为 14/0/0。依赖安全审计成功。[GitHub Actions 46261178074](https://github.com/grard4/algorithm-learning-mcp/actions/runs/46261178074)

| CI 主套件 | Python 3.11 | Python 3.12 | Python 3.13 | Python 3.14 |
| --- | --- | --- | --- | --- |
| Windows | 299/0/2 | 299/0/2 | 299/0/2 | 299/0/2 |
| Ubuntu | 297/0/4 | 297/0/4 | 297/0/4 | 297/0/4 |
| macOS | 296/0/5 | 296/0/5 | 296/0/5 | 296/0/5 |

Windows CI 执行了真实 Junction 和符号链接测试，跳过 WOF 和实际复用。Ubuntu 跳过四个 Windows 专用用例。macOS 另跳过真实复用样本。Windows 和 macOS 本轮真实 inode 复用均为 `NOT VERIFIED`。真实 WOF 与桌面 Codex 实机行为为 `NOT VERIFIED`。

## 兼容性与边界

v1/v2 升级通过独立 `.v3.json` 和 `inspect`、`confirm` 完成。文件清单只覆盖来源树支持的 rollout 文件，目录清单包含扫描到的空目录。缺少基础文件身份时停止确认。各平台的 generation 和出生时间可用性随文件系统及 Python 而异，缺失值也进入摘要。相同的可见弱字段无法区分物理对象，确认值仅绑定实际观测。最终复查到同卷快照发布之间仍有时间间隔，文件系统枚举不具备事务快照语义。

历史写入器将路径与设备/inode 摘要分别去重。硬链接及扫描时消失的文件允许路径数多于身份数，旧格式无法重建逐项映射。身份数超过路径数属于可检测的不一致。保留合法排除记录，字段异常时在发布前终止。既有 v3 迁移收据缺少新增凭据时要求重新确认，操作说明见 `docs/SYNC_AND_DISCOVERY.md`。仅有弱身份的历史命中以汇总数量提示人工确认，排除表本身只参与筛选元数据候选。

`get_learning_preferences` 通过工具错误传递冲突，调用方可以据此询问用户。正文及注释的独立优先级、未知值处理和示例见 `docs/COURSE_RULES.md`。规则正文版本仍为 4。

## 交付清单

- 实现涉及 `discovery_snapshot.py`、`discovery.py`、`sync.py`、`course_language.py`。
- 测试涉及 `tests/regression/test_remaining_snapshot.py`、`tests/regression/test_discovery_v3.py`、`tests/test_language_protocol.py`、`scripts/v022_resource_probe.py`。资源探针保留 5,000 个历史来源的覆盖，核对新的显式命中提示。
- 文档涉及 `CHANGELOG.md`、`docs/COURSE_RULES.md`、`docs/SYNC_AND_DISCOVERY.md` 和本报告。
- 起始工作区有四个已跟踪文件修改及两份未跟踪的历史报告。与 F-02 直接相关的三个文件已纳入修复。`scripts/v022_upgrade_smoke.py` 及两份历史报告保留在原工作区。
