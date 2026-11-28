# 三个上游完整来源与版本钉住记录

> 核对时间：2026-10-29。`setup` 只获取以下不可变 commit 的归档，不从浮动 main 默认抓最新代码。

| 仓库 | commit SHA | 许可证 | 本技能的定位 |
|---|---|---|---|
| https://github.com/simonlin1212/a-stock-data | `cb57c7aba720380b48a11dd065c6db57a2c39db9` | Apache-2.0 | A 股原生 SKILL.md，补充行情/财务/研报/资金/事件驱动/衍生品等 |
| https://github.com/simonlin1212/global-stock-data | `b979239701964eb2f594564e75ed0e4f0fac9315` | Apache-2.0 | 国际股票、SEC/CBOE/FINRA、利率汇率、台湾市场等原生 SKILL.md |
| https://github.com/simonlin1212/Vibe-Research | `db3a7c60afcb643abdf36933294765d1cbfc2b9c` | MIT | 本地多市场投研工作台、真实注册表、data-access、calc、backtest、研究编排和报告 |

归档到本机：

```
~/.aibot-stock-research/
  vendor/
    a-stock-data/SKILL.md
    a-stock-data/LICENSE
    global-stock-data/SKILL.md
    global-stock-data/LICENSE
    Vibe-Research/datasources/registry.json
    Vibe-Research/.agents/skills/
    Vibe-Research/methodology/constitution.md
    Vibe-Research/orchestrator/
    Vibe-Research/desktop/
    Vibe-Research/LICENSE
```

三仓库许可证保留原件，插件自研的脚本和指令不修改其许可证。未包含在 Vibe 已注册/已启用端点中的源 SKILL 内容只作为原版技术文档供用户按需参考，**不能视为通过端到端集成测试**。商用前逐数据源审查。
