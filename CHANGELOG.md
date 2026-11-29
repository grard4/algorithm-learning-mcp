# 变更记录

## 未发布：质量门禁与发布签名

- 增加项目 Ruff 规则、九模块 mypy 检查和纯分支覆盖率门槛。版本标签的资格检查核对受信 SSH 签名及独立批准的提交。操作步骤见 [质量与签名](docs/QUALITY_AND_SIGNING.md)。

## 未发布：F-03 / F-04

- 来源目录枚举、旧清单确认及发布前复查共享目录项和时间预算。深度按来源根计算。
- Zstandard 日志在送入解码器前逐帧检查块数和累计块数。已登记来源的首行校验复用同一解压流。

## 未发布：F-02 / F-01

- 课程规则版本 4 支持独立的旧式授课与注释语言。冲突由偏好工具返回显式错误。发现快照使用独立 `.v3.json`，旧版通过 `inspect` 和 `confirm` 按原件与扫描清单摘要确认迁移。

## v0.2.3 — 2026-11-29

v0.2.3 将中文授课与 GPT 续课约定纳入内置规则版本 `3`，同时收录 F-01 发现目录边界修复。仅支持受信任的本机单用户。升级无需数据库迁移；旧版发现快照不自动转换。先备份，按[发现与同步指南](docs/SYNC_AND_DISCOVERY.md)核验目录；旧快照不影响安全目录中已登记课程的同步。A04 资源限制仍不完整，无公网或多租户保证。

## v0.2.2 — 2026-11-29

- 正式发布范围：受信任本机单用户；CONDITIONALLY_READY，A04 仍 PARTIAL。运行代码完成三平台 × Python 3.11–3.14 CI，各 257 回归 + 14 独立门禁。已完成本机升级、用户真实课程及完整 Codex 重启后原生读取；边界见 [最终门禁报告](docs/V0_2_2_FINAL_RELEASE_GATE_REPORT.md)。

- 真实课程验收补修：导入与同步接受最多九位小数秒，兼容 PowerShell 七位时间戳，保留原文精度及幂等语义。
- 未加引号路径候选在中英文分句标点处结束，避免斜杠短语连带遮挡后续多句摘要；歧义斜杠片段仍保守脱敏，不宣称自然语言与路径可完全区分。新增精度、原子拒绝、摘要边界及真实 MCP 分页回归。

- 2026-11-29 最终门禁补修：中文紧邻 POSIX 路径也脱敏；完整投影后再分页，避免公共包装器再次解释 URL/JSON 片段而改变内容与 offset/total_chars。
- 发现快照损坏、源根身份变化或快照发布失败时，记录 scope=discovery 错误并停止未知来源发现，已登记聊天仍可同步。文件名命中不是登记授权，解析出的未知聊天不会借此导入。
- 新增 11 项持续回归与 14 项独立门禁检查，均纳入三平台 CI；本机真实课程验收及补修后完整重启复读已完成，详见最终门禁报告。
- 三平台独立验收额外发现并修复 Windows 非 UTF-8 输出编码下 worker 错误 JSON 无法输出的问题；使用 JSON Unicode 转义保留内容和退出语义，并增加强制 ASCII 输出回归。

- A14: public MCP projections redact internal paths (including nested audit JSON and paginated text); framework validation errors no longer echo arguments. Original internal evidence is retained.
- A12: count and delimit each Zstandard frame before bounded decoding; remove the second decompression pass. Preserve byte/output/window/ratio limits and valid multi-frame input.
- A13: replace ctime-based discovery with a persistent inventory and birthtime checks. Sources without reliable birthtime require explicit registration. Keep registered-course priority and exclusions; reject incomplete inventories.
- A15: distinguish v0.2.1 from v0.2.2 and keep main separate from the tagged candidate; retain historical audit results. Add cross-platform resource and actual v0.2.1 upgrade smoke checks.
- A04 remains PARTIAL. Scope: trusted local single-user only; no public multi-tenant support. Final results: docs/V0_2_2_FINAL_RELEASE_GATE_REPORT.md.


## v0.2.1 — 2026-11-28

发布提交 `df6c3401d5829cbf99b2734120b9440397acc633`；以下为已纳入该版本的阶段记录，其当时的“未发布/未推送”及计数不代表当前状态。

### 续课输入与发现范围（2026-11-28）

- 初始化指引要求按名称发现工具、按需展开单个定义，普通续课优先专题摘要；新增短交接记录流程，明确不能自动压缩客户端历史。
- 自动发现支持本机 UUID 排除清单，已登记课程优先；资源限制、手动同步和原始归档不变。扫描错误增加不透明源标识，不泄露绝对路径。
- 新增 4 项发现边界测试；全量 186 项回归、静态及依赖一致性检查通过。重启后真实 Codex 续课调用和同步通过；未缓存输入降低但总量基本持平，跨课程差异不能直接归因于改动。

### 第四阶段发布候选验收（2026-11-28）

- 独立复核第三轮 A09/A10/A11 修复，并在 Windows Python 3.14.7 隔离环境重跑质量门禁：176 项通过；静态检查、依赖一致性和漏洞扫描通过。
- 增加 A04 接近预算样本、拒绝路径及四个并发独立会话的实测结果；A04 仍为 `PARTIAL`，没有添加进程级资源上限或修改同步代码。
- 验证隔离初始化、CLI、stdio/回环 HTTP MCP、备份恢复和第二轮 Schema 数据库重复启动；生产数据库未连接或变更。
- 更新发布准备状态和本阶段风险报告。候选尚未推送，因此本轮 GitHub Actions 与正式 Release 均未验证/创建。
- 按用户要求补入多 rollout 分片同步修复：每个源分片独立记录游标与序号偏移，避免较短后续分片被误判为整段聊天缩短；保持同分片重放幂等，并拒绝已导入分片的既有字节被改写/截断（含非消息事件），只允许追加。
- 新增 `sync-sources-v1` 加法迁移及旧 `core-v1` 游标映射回填；冻结的 `core-v1` SQL/checksum 未修改。全量门禁 182 项通过，专项 24 项通过，资源探针 10/10。
- 本候选包含数据库迁移；生产升级前需要备份和副本演练，迁移后不能只回退到不认识该账本的旧代码。

### 第三轮复核（2026-11-27）

- A09 单位错误未复现：0.25.0 C 后端按字节限制窗口，保留 8 MiB；增加真实帧边界、直接解码对照、拒绝无写入与重试测试。
- A10 CLI 错误字典退出码改为 1；命令参数与服务初始化失败输出结构化 JSON；成功的旧形状结果仍退出 0。
- A11 修复不存在 ID、自定义字段名及 Schema 非法值的错误回显；保留标准字段定位、约束类别和安全诊断。
- 本地双 Python 各 176 项通过，10 个资源探针通过。A04 保持 PARTIAL；远程 CI、第三方实机及本轮生产升级未验证。

### 先前源码交付 — 第二轮审计修复（2026-11-27）

- 完成本机备份、升级与真实Codex课程验收，补充验收范围及课程文件修正记录；不将其他客户端或视觉渲染标记为已验证。

- 停用六个未统一校验的旧写接口；legacy MCP、CLI及直接函数不能绕过，旧读取保留，合法写入迁移至update_learning。
- 工具、启动、CLI和同步统一脱敏系统异常，保留稳定错误码和最小诊断信息。
- 规范化导入增加严格Schema、时间戳、数量和UTF-8请求预算；同步增加有界读取/解压、窗口/比率/事件/消息/JSON预算。
- 逻辑拒绝先于归档发布，保留幂等重试、缺失文件恢复及损坏拒绝；修复首次同步未提供可选canonical时报错。
- 新增安全回归、跨平台资源探针、成本测量与Schema演进设计；未修改固定规则正文或生产Schema。

### 先前源码交付 — 内置课程规则与审计修复（2026-11-27，未新增标签）

以下变更通过 PR #1（审计修复）及 PR #2（固定课程规则）交付源码，尚未单独创建新版本标签或 Release；既有 v0.1.1 不包含这些代码变更。

- 新增代码内置课程规则，规则版本为 `2`，通过 MCP 初始化指令直接下发完整正文；只读 `get_course_rules` 返回版本、SHA-256 和内容。
- 默认工具数由 21 增为 22；个人偏好读取接口结构不变，编辑或删除偏好不能修改固定层。
- 迁移经审核的代码风格、写作、Markdown、数学表达和静态验收规则，包括第 7、9 节首段的非 Typora 内容；保留适用条件、明确例外与 GUI 授权边界。
- 补充偏好隔离和真实 stdio/回环 HTTP 协议回归，更新双语入口、配置、迁移、客户端验收流程与当前验证报告。

### 审阅阶段补充

- 修复同正文知识去重时额外证据来源声明绕过校验的问题，保留合法跨专题合并，增加成功与失败回归测试。
- CLI 使用可逆的 JSON Unicode 转义，修复旧 Windows 控制台编码下恢复成功后输出失败的问题；中文路径和返回内容保持完整。

### 独立审计修复

- 拒绝无认证非回环 HTTP 绑定，保留本地 HTTP。
- 校验学习更新的专题归属及显式跨专题证据来源，保留合理的跨聊天/知识关系引用。
- 补全同步消息元数据和不完整日志检查；统一安全、原子且不可覆盖的原始/补充归档写入。
- 拒绝非法概念撤销和非文本补充消息。
- 初始化/迁移原子提交并校验版本与 checksum；备份不覆盖竞争目标，恢复轮换通知 epoch。
- 搜索游标绑定恢复 epoch；偏好隐藏路径并可靠热更新。
- 使用跨平台测试解释器和原生后台锁，补充隔离回归、CI、覆盖率及依赖检查。
- 同一检索快照内复用证据存在性查询，输出保持一致。

PR #1 已合并到 main（`83c73f7`）。审计修复保留原有工具名称和顶层参数；PR #2 另新增 `get_course_rules`。非回环绑定、来源校验、偏好 path 字段及旧游标行为变化见 [历史修复报告](FIX_REPORT.md)，当前验证见 [测试矩阵](TEST_MATRIX.md)。

## v0.1.1 — 2026-11-27

- 将双语 README 和安装教程中的仓库占位符替换为公开仓库地址，区分运行依赖与开发测试依赖。
- 更新公开发布状态、Codex CLI 实测结果和已知限制，避免历史审批失败被误读为当前状态。
- 为阶段性审计标明历史范围，保留真实失败及后续验证证据。
- 创建首个 GitHub Release；此前首次公开提交 `b007bf9` 未创建版本标签。
- 本版本仅修改文档，业务代码、数据库 Schema、许可证及运行配置不变。

## 首次公开提交 — 2026-11-27（未打标签）

- 发布独立、空数据的算法学习 MCP 服务，支持 stdio 与 Streamable HTTP。
- 提供按需学习偏好、多客户端配置说明、来源验证、增量上下文及审计能力。
- 记录隔离工程测试和真实 Codex CLI 的批准、拒绝及合成知识读写验收；其他客户端未做真实测试。
- 使用 PolyForm Noncommercial 1.0.0，限制商业利用；不宣称 OSI 开源。
