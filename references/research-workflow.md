# 六阶段研究及报告生成

研究对象：一个股票/ETF，分别记录 `market`、`symbol`、`as_of` 与本机执行范围。流程复用 Vibe-Research 原有 `methodology/constitution.md`、`.agents/skills/company-research/`、`valuation/`、`earnings-analysis/`、`industry-chain/`、`catalyst-risk/`、`backtest/` 和 `calc/`，不通过文字模拟其真实计算器。

1. **公司画像**：业务构成、关键产品、上下游关系、业务地域、供应商客户、历史股本与公司行动。计算指标前检查原始数据。
2. **财务质量**：营收、利润、扣非、现金流、资产负债、口径与报告期间对齐；区分年初累计值与单季度值。所有计算要提供可复算公式及计算日期。
3. **盈利预期**：机构一致预期和逐篇研报预测不可混为一谈；展示机构数、区间、预测期间及分歧；没有覆盖时填缺失。
4. **估值情景**：PE、PB、历史分位、贴现/情景等必须注明归一化单位与假设，不同币种及不同会计准则不得直接混比。不给单一“必涨/必跌”结论。
5. **风险与反证**：行业景气变化、集中度、竞争、资本开支、监管、治理、流动性、数据质量；每个主张至少提出可证伪指标和观察窗口。
6. **成果与审计**：按 `templates/equity-deep-dive-report.md` 形成含证据字段的报告；Vibe 研究流程中只有 `gate/validator` 放行的报告可标注已通过核验；未通过须保留 incomplete/failed 状态。

## 工作台与 AI

工作台安装：`python scripts/stock.py setup --with-workbench`。启动 `python scripts/stock.py workbench --launch`，查看日志中的真实监听地址和健康检查；页面可提供自选、持仓、回测、产业研究和研究档案。

命令行研究：

```bash
python scripts/stock.py research --symbol 300308 --market SZ --provider cli-codebuddy
python scripts/stock.py research --symbol AAPL --market US --provider cli-codex
```

必须在用户授权后执行，需本机已安装对应 CLI 并已登录，或已设置合法 API 模板。不要自动切换用户的默认模型或误用 API 密钥；AI 运行中断或 gate 未通过时不可标为研究完成。

如需 MCP：`python scripts/stock.py mcp-config` 返回 Vibe 官方 `orchestrator/src/mcp.ts` 的 stdio 接入示意。真正的 MCP 登记属于 WorkBuddy **连接器配置**，不是此 Skill 会偷偷完成的动作。
