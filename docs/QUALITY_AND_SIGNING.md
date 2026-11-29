# 开发检查与发布

使用 `requirements-dev.txt` 和 `requirements-quality.txt` 安装测试依赖。执行 `python -m ruff check .`、`python -m mypy`、`python -m pytest --cov=. --cov-report=json`、`python scripts/check_branch_coverage.py coverage.json`。mypy 在 Python 3.11/Linux 类型模型下检查全部顶层模块，Zstd 强制函数签名，第三方 JSON Schema 使用版本固定的 stub。Ruff 规则见 `pyproject.toml`。项目沿用原格式。覆盖率从仓库根运行，脚本核对生产文件清单、分支分项之和和 69% 下限。CI 为 12 个平台与版本组合分别上传 JUnit 与覆盖率。

## 维护者设置

| GitHub 设置位置 | 具体配置及核验 |
| --- | --- |
| Settings → Rules → Rulesets | 对 `main`、发布用维护分支启用 Active 分支规则。要求 PR、独立审批、关键文件的 code owner 审查、最新提交获批、禁止强推与删除。将 `static`、`dependencies` 及 12 个 `test` 检查设为 required，指定 GitHub Actions 应用。分别检查普通贡献者和管理员的 bypass 列表 |
| Settings → Rules → Rulesets → Tag | 对 `v*` 启用创建、更新和删除限制。分离创建规则和不可移动规则，仅授权的发布身份可创建，更新和删除规则的绕过名单留空。用隔离仓库验证重指向和删除均被拒绝 |
| Settings → Environments | 创建 `release-verification` 和 `release-publish`，指定独立审核人、防止自审，禁止管理员绕过。发布环境仅允许受保护 `main`。配置完成后从部署记录核验审批人、运行 ID 和批准的对象 |
| Settings → Collaborators / GitHub Apps | 审计拥有 Contents 写及管理员权限的身份、PAT、应用和部署密钥。将实际写权限收敛到受控发布身份，开发者通过 fork/PR 工作。管理员属于外部信任边界。用隔离仓库验证开发者通过 API 和 UI 创建 Release 的请求均被拒绝 |
| Settings → Actions | 默认 token 为只读。仅 `release-publish` 环境持有 `RELEASE_PUBLISH_TOKEN`，使用限仓库的短期发布凭据，核对写操作日志与批准的 run |

正式维护者独立核对 SSH 公钥归属、`ssh-keygen -lf signing.pub` 指纹并留存审核记录。私钥由维护者控制，GitHub 账户登记 signing key。维护者可设置仓库本地 `gpg.format=ssh`、`user.signingkey`、`commit.gpgsign=true`、`tag.gpgSign=true`。未来发布提交和 annotated tag 分别签名。轮换时核对新指纹、记录启用时间并撤销旧授权。泄露时冻结发布并审计签署对象。

验证环境保存 `RELEASE_PRINCIPAL`、`RELEASE_KEY_FINGERPRINT`、`RELEASE_ALLOWED_SIGNERS`。名单仅容一行 `principal namespaces="git" ssh-ed25519 BASE64`。根据独立批准记录设置 `APPROVED_RELEASE_COMMIT` 和 `APPROVED_TAG_OBJECT` 为完整对象 SHA。公共信任信息及 SHA 的授权依赖受控环境、审核人和仓库管理员。

从受保护的 `main` 使用 Actions 手动选择 `release_tag`，运行的 SHA 必须等于已批准提交。资格作业在质量矩阵通过后核对标签、签名和提交并上传 `release-receipt`。发布作业在第二个环境获批后核对实时标签对象、各作业结论和收据，再以收据作为 Release 附件。版本标签的普通推送只参与资格检查。发布前对象复查到 API 操作之间的时间窗口依赖远端不可移动标签规则。

第三方离线核对命令如下。

```sh
python scripts/verify_release.py VERSION COMMIT ALLOWED_SIGNERS PRINCIPAL SHA256_FINGERPRINT TAG_OBJECT
```
