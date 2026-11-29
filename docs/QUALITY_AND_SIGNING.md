# 开发检查和发布签名

安装 `requirements-dev.txt` 和 `requirements-quality.txt`。执行 `python -m ruff check .` 和 `python -m mypy`。Ruff 检查维护中的源码、脚本和测试，规则见 `pyproject.toml`。历史证据和本地审计产物独立保存。项目保留原格式。mypy 使用 Python 3.11、Linux 平台类型模型，检查列出的九个模块的函数体，要求 Zstd 解析器完整标注。其他导入保留类型推导，其自身诊断留待下一阶段扩面。mypy 可直接复用本项目的 Python 依赖环境和库提供的类型声明。

运行 `python -m pytest --cov=. --cov-report=json --cov-report=xml`，随后执行 `python scripts/check_branch_coverage.py coverage.json`。基于现有生产模块统计口径，分支命中数除以分支总数须达到 69%。`.coveragerc` 沿用对测试、工具脚本、旧服务器和本地环境的排除。CI 的每个平台分别验收，上传 JSON、XML 和 JUnit。逐步补齐低覆盖的事务失败及系统异常路径后，按最低平台实测值提高门槛。

## SSH 签名

发布者控制私钥。仓库维护者通过独立渠道核对发布者身份以及 `ssh-keygen -lf signing.pub` 的 SHA256 指纹，再把公钥作为 signing key 登记到相应 GitHub 账户。GitHub 使用账户登记的签名公钥验证提交和标签。项目发布验证另外使用受保护环境中的公钥名单。GPG 也支持签名，SSH 方案可用 Git 与 OpenSSH 直接验证。

签名者自行在目标仓库执行以下配置，将 `PATH_TO_SIGNING_PUBLIC_KEY` 指向自己确认的公钥，私钥由本人的 SSH agent 管理。后续发布候选提交和所有正式版本标签均须签名。

```sh
git config --local gpg.format ssh
git config --local user.signingkey PATH_TO_SIGNING_PUBLIC_KEY
git config --local commit.gpgsign true
git config --local tag.gpgSign true
git config --local gpg.ssh.allowedSignersFile PATH_TO_TRUSTED_ALLOWED_SIGNERS
git verify-commit APPROVED_COMMIT
git tag -s VERSION APPROVED_COMMIT -m VERSION
python scripts/verify_release.py VERSION APPROVED_COMMIT PATH_TO_TRUSTED_ALLOWED_SIGNERS
```

未来启用发布前，维护者须将经过审核的验证器置于受保护默认分支，限制 `v*` 标签创建和修改，限制 Release 写权限，并给 `release-verification` 环境配置审核人。环境变量 `RELEASE_ALLOWED_SIGNERS` 每行采用 OpenSSH allowed_signers 格式，例如 `maintainer namespaces="git" ssh-ed25519 PUBLIC_KEY`。`APPROVED_RELEASE_COMMIT` 必须是独立审核的完整提交 SHA。验证器核对标签类型、内部名称、直接目标、标签和提交的 SSH 签名。未来发布作业须依赖 `release-eligibility` 成功才取得写权限。当前工作流只读，管理员通过界面或 API 发布仍受仓库外权限管理约束。

轮换时先通过独立渠道核对新指纹，登记新公钥并记录启用时间，再从活动名单删除旧公钥。泄露时立即冻结发布，撤销密钥和发布凭据，核对最后可信提交并重新授权。把历史公钥、信任有效期、签名对象 SHA 和核验记录保存在独立只读位置，供第三方离线复查。
