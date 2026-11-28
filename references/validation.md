# 测试状态与故障诊断

## 已做的本地静态校验（交付时）

- 单一 `SKILL.md` 入口及 WorkBuddy 官方必填 frontmatter；目录结构、文档资源和存档条目路径全部为 ASCII，正文仍为 UTF-8。
- 统一 Python 命令脚本静态语法、帮助信息、无网络 `status` 和 `setup --plan`。
- 使用模拟 Vibe Registry 的离线命令测试：真实读本地 registry、筛选、拒绝未知端点、检测异常输出，不得把失败误报为成功。
- PNG 图标 512×512 像素、<100KB；ZIP 完整性与路径安全。

## 未能在交付环境完成的动态校验

本构建环境无法直接连接 GitHub、市场数据接口、PyPI 或 WorkBuddy 客户端，因此**三份上游源码的本地安装、实时取数、Vibe 完整依赖安装、WorkBuddy 官方平台解析/上架验证均尚未实际完成**。不要把 ZIP 通过静态检查解释为线上已验证。

## 在真实 Windows/WorkBuddy 上的验收步骤

1. 在 WorkBuddy **技能**类别上传 ZIP，确认解析 `SKILL.md` 并能触发。
2. 运行 `python scripts/stock.py setup --plan` 并由用户授权 `setup --with-data-deps`，确认 `status` 三仓库安装成功。
3. `python scripts/stock.py endpoints --market CN --query 行情` 列出真 ID。
4. `python scripts/stock.py fetch --endpoint fetch_quote --symbol 600519 --market CN` 产生本地 `fetch/fetch_quote.json` 和 raw 证据。如果部分失败，以失败为准排查真实网络与源端状态。
5. 安装 Node 22.18+ 后执行 `setup --with-workbench`，查看上游 `doctor`；运行 `workbench --launch`，浏览器页面健康检查通过后再使用完整研究、回测和 MCP。
6. 明确授权一次 AI 调用，用测试标的运行 `research --symbol 300308 --market SZ --provider cli-codebuddy`，检查运行结果、输出证据和 gate。

## 常见错误

| 症状 | 正确处理 |
|---|---|
| 未安装 / 找不到 registry | `status` → `setup`；网络不能到 GitHub 就停止，别说已部署 |
| GitHub zip 下载失败 | 检查网络/代理/HTTPS；不提供绕过访问控制或来源条款的方案 |
| Python 依赖不可用 | `setup --with-data-deps` 或 `setup --with-workbench` 并看真实安装日志 |
| `unknown_endpoint` | 先 `endpoints`，从当前 registry 挑选 ID |
| 取数 status=partial | 输出真实缺失和错因；不得用空值或旧行情代替 |
| 没有 Vibe Web 前端 | 确认 Node/npm、`setup --with-workbench`、`doctor` 与运行日志 |
| WorkBuddy 不能调用 MCP | 这是技能不是连接器，须在相应 MCP 连接界面自行登记 |

## v1.0.2 上传兼容性检查

- 文件归档路径全部为 ASCII，不再包含中文文件名或目录名。
- 资产 name 保持 `aibot-global-stock-research` 不变；上传须使用原资产的版本更新入口。
- 平台端的加密与发布审核仍需通过在线上传确认。
