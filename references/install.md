# 安装、升级与运行环境

## WorkBuddy 技能上传

采用 WorkBuddy 官网公开的 Skill 结构：`aibot-global-stock-research/SKILL.md`、`references/`、`scripts/`、`templates/`。将包含顶层文件夹的 ZIP 上传 **技能市场** 而非专家或连接器。插件没有 `plugin.json`：该字段是其他类型包的概念，官方 Skill 文档不要求。

操作：WorkBuddy → 专家·技能·连接器 → 技能 → 添加技能／创建技能 → 上传 ZIP（具体按钮随客户端变化）。

## 依赖

- 初次使用：需要本机 Python 3.11+ 与互联网访问 GitHub，下载三个固定版本源码。
- `setup --with-data-deps`：额外用 Python venv 安装 requests、pandas、lxml、akshare、baostock、mootdx 等 Vibe 上游声明依赖。耗时和支持性由网络、PyPI 与本机条件决定。
- `setup --with-workbench`：额外需要 Node.js >=22.18 与 npm；安装完整 UI/编排器，保留上游原安装脚本语义。
- **首次安装不会自动安装、修改或连接用户其他 AI 账号**。模型 API Key 不写入插件和 ZIP。

## 命令

```bash
python scripts/stock.py status
python scripts/stock.py setup --plan
python scripts/stock.py setup --with-data-deps
python scripts/stock.py setup --with-workbench
python scripts/stock.py endpoints --market HK --query 行情
python scripts/stock.py origins
python scripts/stock.py workbench
python scripts/stock.py workbench --launch
python scripts/stock.py mcp-config
```

如果 Windows 使用 `python` 失败，试 `py -3`。`--with-workbench` 必须有 node、npm（从官网下载当前合规版本），错误时运行 `status` 检查。安装目录由 `AIBOT_STOCK_HOME` 环境变量控制，默认用户主目录下 `.aibot-stock-research`。

## 运行安全与版本

- 软件只对 GitHub 固定 SHA 的 zip 做下载与安全解压（限制条目数、文件大小、禁止符号链接/路径穿越）。不能静默改到后续 commit；需要更新时应先审阅改动、备份并更换集成层固定 SHA。
- 下载归档 SHA256 与提交号保存在各源的 `.aibot-source.json`；这是**下载内容校验记录**而非额外的开发者签名。
- 已安装目录存在但版本不一致时拒绝覆盖；Vibe 的 `.local/`、`.venv/`、用户持仓等不得删除。
- 研究文件写在 `.aibot-stock-research/runs/` 或显式指定的 `--out`，不能用旧值冒充实时值。
- `mcp-config` 仅输出 Vibe 官方 MCP 服务启动所需路径，不代表 WorkBuddy 会自行创建 MCP 连接。需要在支持 MCP 的配置界面另行导入。
