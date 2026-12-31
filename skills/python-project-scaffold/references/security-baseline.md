# 安全工程与供应链基线

本基线适用于 Python、Go、Rust 与前端项目，按实际暴露面（本地服务、边缘节点、NAS 应用或公网服务）逐项核对。

## 1. 供应链与依赖锁定

- **锁定输入**：源码库提交确定性锁文件（`uv.lock`、`go.sum`、`Cargo.lock`、`package-lock.json`），构建与 CI 使用只读锁定模式（`uv sync --locked`、`go -mod=readonly`、`cargo --locked`、`npm ci`）。
- **漏洞与许可证审计**：发布前按语言运行对应审计工具（Python `pip-audit`、Go `govulncheck`、Rust `cargo-audit` + `cargo-deny`、前端 `npm audit`），区分开发依赖与运行态依赖，明确记录高危项处置依据。
- **凭据防泄漏**：仓库不保存密钥、令牌、证书、真实 `.env` 或登录态文件；提交前结合密钥扫描（如 `gitleaks`）与人工 `git diff` 复核。

## 2. 路径安全与文件边界

- **防路径穿越与软链逃逸**：所有用户或外部传入路径必须规范化后校验落在授权根目录内，禁止追随越界符号链接（Python 用 `resolve()` + `is_relative_to()` 并检查 `is_symlink()`；Go 1.24+ 优先 `os.Root` 或逐段 `O_NOFOLLOW`；Rust 优先 `cap-std`）。
- **目录权限最小化**：私有运行数据、套接字与临时工作区创建时设置最小权限（如目录 `0700`/`0750`、Unix Socket `0660`），禁止全局可写，禁止在可写目录与生产/模型只读原件之间建硬链接。

## 3. 外部命令、反序列化与配置校验

- **零 Shell 拼接**：调用 `ffmpeg`、`ffprobe` 等宿主工具一律使用固定可执行路径 + 参数数组（Python 禁止 `shell=True`，Go/Rust 直接传参给 `exec.Command` / `Command::new`），对以 `-` 开头的外部文件名增加 `--` 或路径前缀防护。
- **安全解析与反序列化**：禁止在不可信输入上使用 Python `pickle`、`eval`/`exec` 或 `yaml.load`（一律用 `yaml.safe_load`）；限制 HTTP 请求体与表单最大字节数，先鉴权后解析大载荷。
- **启动期严格校验（Fail-Fast）**：配置模型拒绝未知字段（Pydantic `extra="forbid"`、Go `yaml.Decoder.KnownFields(true)`、Rust `#[serde(deny_unknown_fields)]`），启动路径一次校验所有必填项、端口范围与权限边界，缺项或越界立即报错退出，不静默回退到不安全默认值。
