# Client setup references

当前版本见 [v0.2.3](../V0_2_3_RELEASE.md)；下列已完成的实机验收与测试计数仅对应各自注明的提交。

> 当前默认接口为 22 工具，开发分支课程规则版本 `4`（v0.2.3 为 `3`） 随初始化直接下发。升级后重新连接，再核对 `get_course_rules` 和个人偏好；只有确认规则生效后才移除偏好中的重复条目。各客户端仍须独立验收，不能由协议测试推定其遵从初始化指令。详见 [规则迁移](../COURSE_RULES.md)。

Reference scope: client configuration research below dates to 2026-11-27 and is not certification of the latest vendor releases. On 2026-11-29, the scoped Windows Codex real-course, preference-read and post-restart checks passed for v0.2.2; full Desktop and OS isolation coverage and all other actual clients remain unverified. See the [final gate report](../V0_2_2_FINAL_RELEASE_GATE_REPORT.md).

These tutorials launch the same MCP server; there are no per-client server forks. Replace local paths and use a database owned by the current learner. Unless the status matrix records a real-client test, examples are reference-only and unverified.

- [Codex](codex.md)
- [Claude Desktop](claude-desktop.md)
- [Claude Code](claude-code.md)
- [Cursor](cursor.md)
- [VS Code + GitHub Copilot](vscode-copilot.md)
- [Cline](cline.md)
- [Roo Code](roo-code.md)
- [DeepSeek Harness](deepseek-harness.md)
- [Tencent WorkBuddy](workbuddy.md)
- [Windsurf](windsurf.md)
- [Gemini CLI](gemini-cli.md)
- [Continue](continue.md)
- [Goose](goose.md)
- [OpenCode](opencode.md)
- [Google Antigravity](antigravity.md)
- [Qwen Code](qwen-code.md)
- [JetBrains AI Assistant](jetbrains-ai-assistant.md)
- [Kiro](kiro.md)
- [LM Studio](lm-studio.md)
- [LibreChat](librechat.md)
- [Cherry Studio](cherry-studio.md)
- [OpenHands](openhands.md)
- [Zed](zed.md)

Configuration examples require official-schema verification and real-client testing before being treated as supported. Current evidence and open questions are in `docs/AGENT_COMPATIBILITY.md`.

- [Gemini Code Assist](gemini-code-assist.md)（待确认）
- [AnythingLLM](anythingllm.md)（待确认）
