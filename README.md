# AI Toolkit

个人 AI 工具集，包含自定义 Skill 和 MCP 服务。

## 目录结构

```
ai-toolkit/
├── skills/
│   └── poe2-companion/       # PoE2 全能助手 — 通货查询、技能百科、天赋树、暗金装备、BD攻略、过滤器
└── mcp-servers/
    └── poe2-trade-mcp/       # PoE2 交易数据 MCP 服务 — 实时行情、技能/装备数据、天赋节点查询
```

## 项目说明

### poe2-companion (Skill)

流放之路2（Path of Exile 2）的全能助手 Skill，整合了：
- 通货价格实时查询（基于 poe.ninja 数据）
- 技能宝石 / 辅助宝石百科
- 天赋树 Notable / Keystone 搜索
- 暗金装备查询
- BD 攻略整理与 HTML 页面生成
- 过滤器配置

数据来源：poe2db、poe.ninja、采蘑菇（caimogu.net）、maxroll、mobalytics

### poe2-trade-mcp (MCP Server)

为 poe2-companion 提供后端数据支持的 MCP 服务，共 12 个查询工具：
- `get_currency_prices` / `search_currency` / `get_price_trend` — 通货汇率与走势
- `get_league_info` — 联赛信息
- `search_skills` / `search_supports` / `get_support_options` — 技能宝石
- `search_uniques` / `get_uniques_by_slot` — 暗金装备
- `search_notables` / `search_keystones` — 天赋节点
- `get_ascendancy_nodes` — 升华天赋

## 使用

### poe2-trade-mcp

```bash
cd mcp-servers/poe2-trade-mcp
pip install -r requirements.txt
python server.py
```

需要配置为 MCP Server，在 Cherry Studio 等 MCP 客户端中注册。

### poe2-companion

作为 Claude Code / Cherry Studio Skill 加载即可。

## 许可

MIT
