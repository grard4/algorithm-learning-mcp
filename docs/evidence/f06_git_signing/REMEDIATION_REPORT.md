# F-06 Git 签名验收

## 收尾验收，2026-11-29

`PARTIALLY FIXED`，正式发布 `BLOCKED`。本轮 GitHub REST API 核查得到默认分支 `main` 与候选分支均未保护，Rulesets 和 Environments 均为空。默认工作流令牌只读，不能批准 PR，可见协作者角色包含 admin。仓库所有者或持有相应写权限的身份仍可以通过 UI/API 直接创建 Release。正式维护者身份、发布公钥指纹归属以及凭据权限尚待所有者确认。检查时最新 Release 为 `v0.2.3`。分支比 `origin/main` 领先 29 个提交、落后 0 个提交（起始状态）。

代码候选 `096d2f7cd7db225da5cb78dd31c523006cbfa6b0`。`scripts/verify_release.py` 接受独立批准的标签对象 ID、提交 SHA、单个 principal 及 Ed25519 指纹。它限制标签、对象 ID 和名单格式，隔离继承的 Git 环境，将对象复制到全新裸库中重新计算摘要，并用审核过的名单核验两个 SSH 签名。验证成功输出 JSON 收据。Windows 使用 Git 配套 OpenSSH。输入仓库、运行工具和主机仍须来自可信检出环境。

`.github/workflows/quality.yml` 增加第二阶段发布作业。手动在受保护 `main` 运行、同一提交通过静态、矩阵及依赖检查、资格作业成功、环境批准、发布凭据就绪后才可调用发布 API。作业重新查询远端标签对象，核对 `scripts/check_release_receipt.py` 中的 SHA、版本、收据和作业状态，并将收据附于 Release。复查与发布之间仍依赖标签不可移动规则。环境为空时普通仓库变量不能建立经独立确认的信任，正式启用前必须完成保护配置。

`tests/test_signing_gate.py` 实际调用 Git 与 SSH，用临时 Ed25519 密钥覆盖有效对象，以及未签名提交、未签名或轻量标签、未知身份、错误目标、签后改动、名单缺失、principal 或指纹不符、标签对象不符。真实有效签名产生的收据进入第二阶段检查，独立改变测试、静态、审计、资格结论或标签对象均拒绝。作业取消和跳过是隔离输入测试。托管环境的审批和 UI/API 拒绝均为 `NOT VERIFIED`。本次分支推送按条件跳过真实资格及发布作业。未创建正式版本。

本机与矩阵证据见同批 F-05 报告。所有者设置的位置、具体值、审批及复验顺序见 `docs/QUALITY_AND_SIGNING.md`。建议先完成仓库治理和发布身份验收，再启动 v0.2.4 正式发布准备。

代码候选 CI Run `46267440720`，12 格矩阵逐份核对。每个 Python 版本分别为 Windows 340/0/2、Ubuntu 338/0/4、macOS 337/0/5，独立门禁均为 14/0/0。资格、发布两个托管作业的实际结论均为 `skipped`。

## 上一轮记录

`PARTIALLY FIXED`。技术验证器和隔离签名用例已通过。正式签名身份和托管发布链的端到端验收均为 `NOT VERIFIED`。整体为 `CONDITIONALLY READY`。

2026-11-29，分支 `fix/v024-f01-f02`，候选 `ccea6f74f43622cbfc3b4f1fd42f911db3a43754`。本机 `git config --show-origin --get-regexp` 未找到启用的提交、标签签名及签名者配置。Windows 上可调用 OpenSSH，`gpg` 未在 PATH。旧 `v0.2.3` 为 annotated tag，对象 `a70fb489ad30540f8e3798d16658034069586922`，`git verify-tag v0.2.3` 返回 `no signature found`。该历史对象保留原位。

## 实现与信任

`scripts/verify_release.py` 接受版本名称、独立批准的完整提交 SHA 和仓库外的 SSH allowed signers 文件。它固定标签对象 ID，核对对象类型、签名对象内部的标签名、直接提交目标和 SSH 签名格式，然后分别执行 `git verify-tag`、`git verify-commit`。签名与标签内容及批准的提交均须匹配。公钥持有人的真实身份由维护者通过独立渠道核对指纹。

`.github/workflows/quality.yml` 新增只读 `release-eligibility`，依赖原有质量、矩阵和依赖审计。验证器取自默认分支，公钥清单和独立批准的提交来自 `release-verification` 环境。源码、测试、CHANGELOG 和操作说明均包含在候选中。签名者本地配置、轮换、撤销及历史验证步骤见 `docs/QUALITY_AND_SIGNING.md`。

## 实测与待验收

`python -m pytest -q tests/test_signing_gate.py` 的六个场景均随 Windows 本机完整套件及 CI 主套件执行。临时私钥由真实 `ssh-keygen` 创建，临时仓库内的提交和标签由 Git 签名。合法签名通过，轻量标签、未签名 annotated tag、未知签名者、签后改动的标签内容、错误批准目标均返回非零。私钥保存在测试临时目录内。

Windows 11 / Python 3.14.7 完整套件 322/0/6，独立门禁 14/0/0。三平台四版本的完整计数、跳过原因、JUnit 和依赖审计见同批次 F-05 报告。分支推送在 GitHub 上使 `release-eligibility` 按条件跳过。没有实际 tag 事件触发受保护环境，因签名失败而跳过真实发布作业的结果为 `NOT VERIFIED`。[CI Run 46265201192](https://github.com/grard4/algorithm-learning-mcp/actions/runs/46265201192)

进入正式发布前需要用户独立确认公钥及指纹，登记账户签名公钥，批准受保护环境名单、提交 SHA 和审核人，在保护默认分支和标签命名空间后核验实际托管链。仓库工作流验签无法单独约束持有 GitHub 发布写权限的管理员。当前只读候选交付人工审核。
