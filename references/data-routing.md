# 三仓库统一数据路由

| 用户需求 | 数据与执行优先级 | 校验要求 |
|---|---|---|
| A股实时行情、股票K线、财务、研报、互动、资金/龙虎榜、ETF/期货、可转债 | Vibe 注册表 `market=CN` 中已启用端点，源于其移植的 a-stock-data + 自研数据层；额外原版 a-stock-data `SKILL.md` 按需人工查阅 | 检查对应交易所、代码、复权、北交所老号与是否僵尸报价 |
| 美股实时行情、SEC 财报、Filing、Form4、13F、CBOE、利率/汇率、做空、EIA | Vibe 注册表 `market=US` 或跨市场条目；原版 global-stock-data `SKILL.md` 辅助选择 | SEC 必须正确声明真实身份与联系方式，区分交易所或延迟价 |
| 港股行情、AH 溢价、港股公司基本面 | Vibe 注册表 `market=HK` 和 `symbol_kind=global` 的条目 | 港币/人民币换算、交易时间、配股与公司行动 |
| 产业研究、个股深度研究、多空辩论、回测 | Vibe-Research 的编排器、计算层、工作台 | 上游 validator / gate 与 evidence；模型无权编造走势或收益 |
| 原版 Skill 独有但 Vibe registry 无此 ID 的端点 | 原版保留在 `vendor/a-stock-data/SKILL.md` 或 `vendor/global-stock-data/SKILL.md` 供读取；**没有统一 CLI 自动适配** | 不得伪称“已整合并可直接执行”；核查具体 Python 示例与数据源条款后再独立调用 |

## 精确路由

`python scripts/stock.py endpoints --market CN --query 行情 --limit 50` 返回的是当前本地 Vibe 真实 registry。字段包括 id、title、market、layer、source、compliance、enabled、auth_env、symbol_kind。AI 必须从此输出中选择 id，**不得先入为主编造新 ID**。

示例（仅 `fetch_quote` 是从真实仓库 registry 核验过的端点）：

```bash
python scripts/stock.py fetch --endpoint fetch_quote --symbol 600519 --market CN
```

数据写到运行目录，每条证据保留 `period`、`as_of`、`unit`、`currency`、`source`、`endpoint`、`raw_ref`。函数退出码 2 表示 partial，不得省略缺失项。

## 默认研究边界

- 区分实时、延时、盘前、盘后、上日收盘、历史行情与源端无数据。
- 官方、非官方、海外作者意见是不同类型证据。作者评论仅代表观点，必须核验发布日期、原文语境，不得套用市场价格的可信度。
- 涉及投资者观点时以具体公司、实际业务线、盈利/估值预期和反证为中心，避免泛化成宏观政策报告。
- 任何交易指令、实盘下单、帐户抓取、后台长期轮询均不属于这个 Skill 的自动授权范围。
