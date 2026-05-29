# PoE2 Companion 技能设计文档

> 日期: 2026-05-29
> 版本: v1
> 状态: 设计稿

## 1. 概述

将已有的 PoE2 Trade MCP 服务（12个工具）、BD攻略页面制作能力、过滤器操作能力整合为一个完整的技能，提供标准化的操作流程和自动化脚本，使 AI 能可靠地完成 PoE2 相关的查询、分析、内容制作任务。

## 2. 文件结构

```
poe2-companion/
├── SKILL.md                    ← 核心：触发规则 + SOP + Few-Shot + 反模式
├── specs/                      ← 设计文档
│   └── 2026-05-29-poe2-companion-design.md
├── scripts/
│   ├── update_data.py          ← 刷新 PoB2 数据
│   ├── scrape_guide.py         ← 爬取 Maxroll 攻略 → JSON
│   └── gen_html.py             ← JSON → 汉化 HTML
└── templates/
    └── guide_template.html     ← 攻略页面生成模板
```

## 3. 模块设计

### 3.1 SKILL.md

#### 触发条件
当用户输入包含以下关键词时激活：
- PoE2/流放之路2/流亡/POE2/poe2
- BD/Build/攻略/指南
- 通货/价格/c/Chaos/Divine/Exalted/神圣/崇高/混沌
- 技能/天赋/暗金/装备/Unique/Notable/Keystone/升华
- 过滤器/屏蔽/显示/Filter

#### 场景→工具映射

| 用户意图 | 关键词 | 动作 | 输出 |
|---------|--------|------|------|
| 查物价 | 多少c/价格/汇率 | `search_currency` / `get_currency_prices` | 格式化文本 |
| 查走势 | 走势/涨跌/趋势 | `get_price_trend` | 文本+走势条 |
| 查技能 | 技能数据/什么效果 | `search_skills` | 技能详情 |
| 查辅助搭配 | 连什么/怎么连/辅助 | `get_support_options` | 推荐列表 |
| 查暗金 | 暗金/部位列表 | `search_uniques` / `get_uniques_by_slot` | 装备详情 |
| 查天赋 | 天赋节点/升华 | `search_notables` / `search_keystones` / `get_ascendancy_nodes` | 节点详情 |
| 做攻略 | 整理/汉化/做成页面 | scrape_guide.py + gen_html.py | HTML页面 |
| 做过滤器 | 过滤器/屏蔽/白菜 | 浏览器操作白菜工坊 | 完成 |

#### SOP：攻略页面制作（5步法）

1. **确认来源** — 用户给 URL / 指定 BD 名 / 告诉我去哪找
2. **爬取结构化** — `scrape_guide.py <URL>` 输出 JSON
3. **生成页面** — `gen_html.py <JSON>` 输出 `F:\输出结果\<文件名>.html`
4. **人工核查** — 打开HTML快速验证关键数据（技能等级/暗金/天赋名）
5. **交付** — 告知用户路径，询问修改意见

#### SOP：日常查询（3步法）

1. **识别意图** — 从用户输入识别要查什么
2. **调工具** — 调用对应 MCP 工具，中英文关键词都转 English
3. **输出** — 格式化展示，需要深度分析时综合多个工具结果给建议

#### SOP：过滤器配置（4步法）

1. **确认需求** — 屏蔽什么/显示什么/改颜色
2. **打开白菜工坊** — 浏览器 navigate 到 poe2ggg.com
3. **操作界面** — 选阶段/选分类/调颜色/生成
4. **告知用户** — 完成

#### Few-Shot 示例

**示例1：查物价**
```
用户：神圣石多少c
AI 动作：search_currency("神圣")
输出：神圣石 (Divine Orb): 22.07c 📉-47.1%
```

**示例2：查技能+辅助推荐**
```
用户：闪电箭怎么连辅助
AI 动作：search_skills("Lightning Arrow") → get_support_options("Lightning Arrow")
输出：技能信息 + 推荐辅助列表（按标签匹配度排序）
```

**示例3：做攻略页面**
```
用户：把这个攻略整理成页面 https://maxroll.gg/...
AI 动作：scrape_guide.py(URL) → gen_html.py(JSON)
输出：页面已生成至 F:\输出结果\xxx.html
```

**示例4：综合BD分析**
```
用户：Siege Cascade Tactician 怎么样
AI 动作：search_skills("Siege Cascade") + search_uniques(slot="gloves") + get_ascendancy_nodes("Tactician")
输出：综合给出 核心机制+关键装备+升华评价
```

#### 反模式清单

| 反模式 | 正确做法 |
|--------|---------|
| ❌ 查物价时自己编造数据 | ✅ 必须调 MCP 工具，数据来自 poe.ninja |
| ❌ 查技能时不说版本 | ✅ 标注"基于0.5.0 PoB2数据" |
| ❌ 做攻略页面不标来源 | ✅ 页面注明 Maxroll 原文链接 |
| ❌ 装备效果凭记忆写 | ✅ 调 MCP search_uniques 查准确词缀 |
| ❌ 天赋效果自己概括 | ✅ 调 search_notables/keystones 查原始数据 |
| ❌ 一次性调所有MCP工具 | ✅ 只调用用户问题相关的工具 |

### 3.2 scrape_guide.py

**输入:** Maxroll 攻略 URL  
**输出:** 结构化 JSON 到 stdout/文件

**JSON 结构:**
```json
{
  "guide": {
    "title": "手雷佣兵练级指南",
    "author": "ZiggyD",
    "version": "0.5.0",
    "updated": "2026-05-28",
    "url": "https://maxroll.gg/..."
  },
  "skills": [
    {
      "name_cn": "爆炸手雷",
      "name_en": "Explosive Grenade",
      "type": "攻击/榴弹/火焰",
      "level": 1,
      "description": "核心输出...",
      "supports": ["多重射击I", "元素武装", "短引信I"]
    }
  ],
  "passives": [
    {
      "name_cn": "手雷兵",
      "name_en": "Grenadier",
      "type": "notable",
      "order": 1,
      "description": "手雷冷却缩短+增伤"
    }
  ],
  "gear": [
    {
      "slot": "武器",
      "name_cn": "轰炸十字弓",
      "name_en": "Bombard Crossbow",
      "level": 33,
      "stats": ["额外发射手雷"]
    }
  ],
  "ascendancy": { "name": "Tactician", "nodes": [...] },
  "rotation": { "clearing": [...], "bossing": [...] },
  "phases": [{"level": "1-6", "focus": "碎片弹过渡", "skills": [...], "gear": [...]}],
  "notes": [...]
}
```

**处理方式:**
- 用 browser_navigate + browser_snapshot 获取页面内容
- 或直接 browse_page 提取文本
- 用 LLM 从文本中提取结构化信息
- 输出 JSON

### 3.3 gen_html.py

**输入:** 结构化 JSON  
**输出:** 汉化 HTML 页面到 `F:\输出结果\`

**处理方式:**
- 读取 JSON + guide_template.html 模板
- 填充模板：技能表/天赋节点/装备/流程/操作循环
- 中英对照规则：技能名/天赋名/装备名/暗金名 保留英文括号标注，描述全中文
- 添加原文链接
- 输出到 F:\输出结果\

**模板要求:**
- 深色主题（PoE2 风格）
- 章节可折叠
- 流程阶段可点击展开
- 中英对照表格
- 响应式布局

### 3.4 update_data.py

**输入:** 无  
**输出:** 更新 `F:\poe2-trade-mcp\data\` 下 JSON 文件

**内容:**
- 从 GitHub API 拉取 PoB2 最新数据
- 更新 gems.json / uniques.json / passive_nodes.json / skill_translations.json
- 报告更新结果（新增/变更数量）

## 4. 数据流

```
用户请求 → SKILL.md 触发
    │
    ├─ 日常查询 → 调 MCP 工具 → 格式化输出
    │
    ├─ 攻略制作 → scrape_guide.py → gen_html.py → HTML 页面
    │
    ├─ 过滤器    → 浏览器操作白菜工坊 → 完成
    │
    └─ 数据更新 → update_data.py → 更新 data/
```

## 5. 边界处理

| 场景 | 处理方式 |
|------|---------|
| 用户给的 URL 不是 Maxroll | 尝试爬取，失败时告知用户支持哪些来源 |
| MCP 工具查询超时 | 重试一次，仍失败则告知"数据源暂时不可用" |
| 页面制作时中文翻译缺失 | 保留英文名，标注"暂无官方译名" |
| PoB2 数据不包含新版本技能 | 标注"该技能在 PoB2 数据中未收录，可能为最新版本新增" |
| 过滤器页面加载失败 | 告知用户手动操作，提供步骤指引 |
