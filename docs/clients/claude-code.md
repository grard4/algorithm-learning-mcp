# Claude Code 接入说明

> Reference scope: configuration research dated 2026-11-27; this client has not been tested locally for v0.2.3. Examples are not a claim of compatibility with the latest vendor release. See the [current client matrix](../AGENT_COMPATIBILITY.md).

状态：理论兼容，待验证。本机未安装 Claude Code，版本、握手、工具调用、进度写入与偏好读取均未实测。

官方入口：https://code.claude.com/docs/en/mcp

本轮访问官方 HTML 与 Markdown 页面均返回 HTTP 403，不能核实当前配置命令和存储位置，因此不填入猜测的路径或字段。原客户端目录曾指向不存在的本页，现已补齐，并将原矩阵中缺乏可复核配置材料的“协议层适配”下调为待验证。

## 环境与配置要求

服务端需要 Python 3.11+、本地 SQLite 和独立的 ALGORITHM_KB、ALGORITHM_PREFERENCES。客户端支持的 stdio/HTTP 配置方式、文件位置及版本适用范围须按其可访问的官方文档确认。所有客户端使用同一个 server.py，不另外维护服务器源码。

## 验证流程

配置完成后依次验证初始化（确认完整固定规则）、tools/list（默认 22 工具）、get_course_rules（核对分支版本 `4`（v0.2.3 标签为 `3`）、哈希与正文）、get_learning_preferences、临时数据库注册/读取、带证据的 update_learning 和重启后持久化。服务器读取偏好文件不证明客户端自身具有本地文件访问能力。

出现错误时检查解释器绝对路径、运行依赖、客户端支持版本、服务器标准错误与正常审批流程。不要降低安全策略，也不要用连接成功代替实际工具调用。未取得官方配置细节和真实客户端结果前，本页仅为待验证入口。

升级后重新连接以接收新版初始化指令。上述查询是验收流程；日常已有固定规则正文时无需重复获取。私人偏好不能修改固定层，迁移与回滚见 [内置课程规则](../COURSE_RULES.md)。
