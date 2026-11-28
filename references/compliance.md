# 数据源、许可证与执行边界

## 开源代码许可证

- `simonlin1212/a-stock-data` — Apache License 2.0
- `simonlin1212/global-stock-data` — Apache License 2.0
- `simonlin1212/Vibe-Research` — MIT License
- 作者均为 Simon 林 (simonlin1212)。三个项目原许可证保留在各自下载目录的 `LICENSE`；不得用 AIBOT 品牌取代上游著作权声明。

**代码许可证 ≠ 行情/研报/转载资料的数据授权**。三个项目公开源代码，也不意味着所有 API 可以合法商用、再分发、批量抓取或者绕过反爬限制。

## 数据来源策略

- 先查 Vibe Registry 每个端点的 `compliance` / `enabled` / `auth_env` / 来源。未通过许可审查的来源不作为商业化产品的默认公开 API。
- SEC EDGAR 正规请求必须有真实有效的用户联系信息（如 Vibe 的 `VRA_SEC_CONTACT`），尊重 SEC 官方频率限制。不得填写虚构姓名、邮箱。
- FINRA、CBOE、Yahoo、Nasdaq、东财、新浪、腾讯及各类研报/新闻版权与自动化条款不同，取数前核对当前服务条款及使用目的。上游 `global-stock-data` README 将数据源分成 S/B/C/D 四档，并明确部分接口禁止未经许可的自动抓取，不能将“零鉴权”等同于“随意商用”。
- 上游明确禁用/拒绝的端点，此技能同样不得绕过禁用开关使用；401/403/429 时不得继续高并发重试或绕过访问控制。
- 用户资产、交易凭证、券商账户令牌、API Key 不保存在 README、输出报告、ZIP 或公共 git 仓库；不执行买卖单。
- 用户若将此技能用于公开发布或有偿金融产品，须另行验证每个上游数据许可及适用法律、牌照要求。

## 报告规则

每个数字都要说明 `fetched_at`、`as_of`、`source`、`endpoint`、`unit`、`currency`、`raw_ref`（若可用）。数据来源不可访问时标出无法核实。历史回测必须声明样本区间、成本、可交易性、前视偏差和幸存者偏差。
