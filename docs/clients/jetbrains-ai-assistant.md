# JetBrains AI Assistant setup

> Reference scope: configuration research dated 2026-11-27; this client has not been tested locally for v0.2.3. Examples are not a claim of compatibility with the latest vendor release. See the [current client matrix](../AGENT_COMPATIBILITY.md).

**Actual client test:** the client is not installed in this test environment. Exact official MCP configuration schema, configuration path, transport support, and supported version were not confirmed in this audit.

This server can be tested with the client only if its official documentation confirms an MCP client that supports local stdio or Streamable HTTP. Use the same `server.py` and a dedicated learner database; do not copy another client's config syntax. No configuration example is provided while the official schema is unconfirmed.

Before claiming support, record the client version and OS, official configuration source, MCP version and transport, discovered tool list, `get_learning_preferences`, read/write persistence, restart behavior, and sanitized logs. Common issues to investigate after official setup is confirmed: wrong Python path, missing dependencies, trust prompts, transport mismatch, and database permissions.


## 统一验收要求

本页配置与客户端实测是两个独立结论。除报告明确记录的 Codex 部分验证外，本机未安装这些客户端；未确认的版本、路径和字段均保留待确认，不保证示例直接可用。

服务端要求 Python 3.11+、本地 SQLite 和独立数据路径。偏好文件由服务器通过 `ALGORITHM_PREFERENCES` 读取；这不证明客户端自身拥有本地文件访问能力。未实测客户端的直接本地文件访问、偏好工具调用、进度写入和持久化均待验证。

验收顺序：初始化（确认完整固定规则） → tools/list（默认 22 工具） → get_course_rules（核对分支版本 `4`（v0.2.3 标签为 `3`）、哈希与正文） → get_learning_preferences → 临时数据库注册/读取 → 带证据更新 → 重启后读取。失败时保留错误，检查路径、解释器、权限、传输和当前客户端配置文档；不得绕过审批或用连接成功替代完整测试。所有写入验证只使用临时数据库。

升级后重新连接以接收新版初始化指令。上述查询是验收流程；日常已有固定规则正文时无需重复获取。私人偏好不能修改固定层，迁移与回滚见 [内置课程规则](../COURSE_RULES.md)。
