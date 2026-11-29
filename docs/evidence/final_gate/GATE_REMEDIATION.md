# 2026-11-29 最终门禁补修

> 历史证据：以下结果和待办仅描述记录时点。v0.2.2 当前结论见 [最终门禁报告](../../V0_2_2_FINAL_RELEASE_GATE_REPORT.md)；最终标签提交的 CI 见 Release 发布证据。

独立门禁在 `ab15fa4abddae7467b414c7033979fceb08ca148` 得到 NOT_READY。此目录原始 `ci-final.json`、`summary.json`、`independent.xml`、复现 JSON 和校验清单描述该历史候选，保留作为红灯证据；不要将它们误认作后续修复的最终 CI。

## 修复与回归

- G01：POSIX 路径起点不再用 Unicode `\w` 排除中文前缀。新增中文、标点及其他字符相邻场景。
- G01-P：`public_page` 在完整数据投影后切片，使用客户端无法构造的内部字符串类型保留投影来源。公共输出包装器不会重新解释分页后的 URL/JSON 片段。真实 MCP 同时验证历史与知识读取的逐页内容、offset、total_chars、拼接结果和原文不变。
- G02：发现边界错误记录到返回结果，未知来源保持 fail-closed，已登记来源继续同步。文件名只是扫描提示；已登记旁路禁止创建解析后仍未知的聊天。快照不删除、不重建。
- 原生恢复回归覆盖损坏快照、源根替换、发布故障、rename/hardlink、并发初始化；相同测试纳入 Windows/Linux/macOS CI，运行结果按实际 runner 判定。

修复前新增持续回归为 7 failed、3 passed；首次修复后专项 10 passed，原独立门禁本地 14 passed。随后真实 Windows CI 在截断日志恢复场景发现 worker 的中文 JSON 在非 UTF-8 stdout 下触发 UnicodeEncodeError；新增强制 ASCII 回归先复现再修复，JSON 改用 Unicode 转义，不更改错误码或退出语义。最终专项为 11 项。

完整 CI 应包含 `tests/` 的 232 项与额外独立 14 项，两份 JUnit 都必须无失败、无跳过，并保留原有 17 场景资源检查、真实 v0.2.1 升级与依赖审计。

本文件随修复提交，不能在提交前预先宣告该最终提交的 CI 通过。最终精确 SHA 的运行/产物证据须在提交后核验。本机升级另需验证备份、旧私有适配器、生产数据完整性；用户真实生成课程前仍只能等待实机验收。A04 PARTIAL、单用户限制及其他历史风险不因本补丁消失。

CI 使用 `scripts/gate_checks/test_independent_gate.py`，接受 `GATE_EVIDENCE_DIR` 指定新的复现输出目录，默认写入忽略目录，CI 指向 runner 临时目录。本目录原独立脚本和红灯证据保持原样。

首次补修 CI 发现历史脚本与当前脚本同名导致 pytest 收集冲突。默认测试目录明确为 `tests/`，独立门禁仍由单独 Step 完整执行；没有用 skip/xfail 隐藏失败，历史红灯证据不作为第二份运行套件。
