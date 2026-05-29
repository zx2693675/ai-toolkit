---
name: poe2-companion
description: PoE2 全能助手 — 通货查询/技能装备百科/天赋树/BD攻略/过滤器。整合了 MCP 数据服务（12个查询工具）和攻略页面制作脚本。当用户询问流放之路2相关、PoE2、BD/Build、通货价格、技能装备、过滤器、天赋节点、暗金装备时，必须使用此技能。也适用于用户要求"整理攻略""汉化页面""做成页面""帮忙配置过滤器"等场景。注意：用户只要提到任何 PoE2 物品名（如 Divine、Exalted、Chaos）、技能名（Ice Nova、Lightning Arrow）、暗金名（Headhunter）、BD名、天赋节点名，即使没有明确说"查"，也应触发此技能。
---

# PoE2 Companion — 流放之路2 全能助手

## 1. 场景→工具映射

| 用户意图 | 关键词 | 调用的工具 | 输出形式 |
|---------|--------|-----------|---------|
| 查物价 | 多少c、价格、汇率、神圣、Divine、Chaos | `search_currency` / `get_currency_prices` | 文本行情 |
| 查走势 | 走势、涨跌、趋势 | `get_price_trend` | 文本+走势条 |
| 查技能 | 技能数据、什么效果、Lightning Arrow、闪电箭 | `search_skills` | 技能详情+中英对照 |
| 查辅助搭配 | 连什么、怎么连、辅助宝石 | `get_support_options` | 推荐列表+匹配度 |
| 查暗金 | 暗金、Unique、猎首、Headhunter | `search_uniques` / `get_uniques_by_slot` | 装备列表+词缀 |
| 查天赋 | Notable、天赋节点、Keystone、升华 | `search_notables` / `search_keystones` / `get_ascendancy_nodes` | 节点详情 |
| 做BD攻略 | 整理BD、汉化BD、做成BD页面 | scrape_guide.py + gen_html.py | HTML页面 |
| 做剧情/综合攻略 | 合并多篇攻略、逐区通关、开荒指南 | 手工编写HTML（poe2-companion暗金主题样式） | HTML页面 |
| 做攻略门户 | 攻略全集、导航首页 | 手工编写HTML | HTML导航页 |
| 统一导航栏 | 所有攻略页加顶部导航条 | 手工编辑各HTML文件 | 所有页面可互相跳转 |
| 搞过滤器 | 过滤器、屏蔽、显示、白菜 | 浏览器操作白菜工坊 | 配置完成 |

**重要：只调用用户问题相关的工具，不要一次性调所有 MCP 工具。**

## 2. SOP：日常查询（3步法）

```
Step 1 → 识别用户意图：查物价/技能/暗金/天赋
Step 2 → 调用对应 MCP 工具，关键词转英文
Step 3 → 格式化输出，需要深度分析时综合多个工具结果
```

### Few-Shot：查物价
```
用户：神圣石多少c
→ 调 search_currency("神圣")
输出：神圣石 (Divine Orb): 22.07c 📉-47.1%
```

### Few-Shot：查辅助搭配
```
用户：闪电箭怎么连辅助
→ 调 search_skills("Lightning Arrow") 确认技能
→ 调 get_support_options("Lightning Arrow")
输出：技能信息 + 推荐辅助列表（按匹配度排序）
```

### Few-Shot：综合BD分析
```
用户：Siege Cascade Tactician 怎么样
→ 调 search_skills("Siege Cascade") 查核心技能
→ 调 search_uniques(slot="gloves") 查核心暗金 Sine Aequo
→ 调 get_ascendancy_nodes("Tactician") 查升华
输出：核心机制 + 关键装备 + 升华评价
```

## 3. SOP：综合攻略页面制作（手工编写版）
	
当需要合并多篇攻略（如剧情通关+开荒指南）或制作门户页面时，由于内容是非结构化文本而非 JSON 数据，不便使用 gen_html.py，改为直接编写 HTML：

```
Step 1 → 确认来源URL（多个来源时分别获取）
Step 2 → 用 browse_page 获取各来源完整内容
         注意：Maxroll SPA 页面可能有懒加载，需要浏览器交互获取被截断的部分
         （点击下拉菜单选中章节 / 点击翻页按钮切换技能阶段等）
Step 3 → 用 poe2-companion 模板样式手工编写 HTML
         模板文件：templates/guide_template.html
         关键样式变量：--bg #0b0b12 / --accent #c8a84e / --card #1a1a2e / --border #2a2a4a
Step 4 → 所有攻略页面统一添加导航栏（nav-bar）：
         <div class="nav-bar" style="background:var(--surface);position:sticky;top:0;z-index:100">
         <a href="PoE2 攻略全集.html">🏠 攻略全集</a> | <a href="...">其它页面</a>
         </div>
Step 5 → 创建/更新门户首页 PoE2 攻略全集.html 添加卡片入口
Step 6 → 保存到 F:\输出结果\，告知用户路径
```

### 综合攻略页面结构规范
- **剧情通关页**：分区（剧情+开荒指南）→ 装备速查表 → 速通流程卡片 → 技巧章节 → 逐区攻略 → 永久Buff汇总 → 药剂表
- **BD攻略页**：总览(思维导图) → 技能(分阶段) → 天赋 → 升华 → 装备 → 流程阶段 → 操作循环 → 技能连接(按阶段分表) → 终局转型 → 总结 + 注意事项
- **门户页**：分类卡片(剧情开荒/BD攻略/工具资料)，每卡片含标题+描述+标签+作者+跳转链接

### 现有攻略页面清单
```
F:\输出结果\PoE2 攻略全集.html                          ← 门户首页
F:\输出结果\PoE2 剧情通关+开荒升级指南 0.5.0.html        ← 剧情+开荒
F:\输出结果\手雷佣兵练级指南.html                        ← 手雷佣兵BD
F:\输出结果\PoE2_BD攻略查询.html                         ← BD速查工具
```

## 4. SOP：攻略页面制作（gen_html.py版）

```
Step 1 → 确认来源（用户给URL / 指定BD名）
Step 2 → 爬取结构化：用 browse_page 获取页面内容
         然后用 LLM 提取为结构化 JSON 保存到临时文件：
         skills[{name_cn,name_en,type,level,desc,supports}]
         passives[{name_cn,name_en,type,order,desc}]
         gear[{slot,name_cn,name_en,stats}]
         ascendancy{name,nodes[{name_cn,name_en,desc}]}
         rotation{clearing[],bossing[]}
         phases[{level,focus,skills,gear,tip}]
         notes[]
Step 3 → gen_html.py <JSON路径> [-o <输出路径>]
         脚本会读取 templates/guide_template.html 模板并填充内容
         默认输出到 F:\输出结果\<标题>.html
Step 4 → 人工核查关键数据（技能等级/暗金名/天赋名）
Step 5 → 告知用户路径，询问修改意见
```

**相关文件：**
- `scripts/gen_html.py` — 生成器脚本
- `templates/guide_template.html` — HTML 模板（可单独修改样式）
- 模板占位符：`__TITLE__` / `__META__` / `__CONTENT__` / `__SOURCE__` / `__VERSION__`

### 攻略页面中英对照规范
- **技能名**：爆炸手雷 (Explosive Grenade) ✅ 保留英文
- **天赋名**：手雷兵 (Grenadier) ✅ 保留英文
- **装备名**：三龙头盔 (The Three Dragons) ✅ 保留英文
- **暗金名**：保留英文
- **描述文字**：只写中文，不要混杂英文
- **辅助宝石**：中文名 (英文名) 格式
- **标注来源**：页面底部注明 Maxroll 原文链接 + 版本号

## 5. SOP：过滤器配置（4步法）

```
Step 1 → 确认需求（屏蔽什么/显示什么/改什么颜色）
Step 2 → 浏览器 navigate 到白菜工坊 poe2ggg.com
Step 3 → 操作界面：选阶段/选分类/调颜色/生成
Step 4 → 告知用户完成
```

## 6. 快捷短语

以下为 CherryStudio 快捷短语，用户输入即可快速触发：

| 快捷指令 | 功能 |
|---------|------|
| `poe2 查物价 ${通货名}` | 查询指定通货的混沌石价格 |
| `poe2 查技能 ${技能名}` | 查询技能宝石详细信息 |
| `poe2 查暗金 ${部位}` | 按部位列出暗金装备 |
| `poe2 辅助推荐 ${技能名}` | 查询技能的推荐辅助宝石搭配 |
| `poe2 通货汇率` | 列出全部通货汇率 |
| `poe2 升华 ${升华名}` | 查看升华天赋树 |
| `poe2 走势 ${通货名}` | 查看7日走势 |
| `poe2 练级指南` | 打开手雷佣兵练级攻略 |
| `poe2 攻略查询` | 打开BD攻略查询页面 |
| `poe2 剧情通关` | 打开剧情通关+开荒升级指南 |
| `poe2 攻略全集` | 打开攻略门户首页 |
| `poe2 手雷连接` | 查看手雷佣兵技能连接表 |
| `poe2 赛季信息` | 查看赛季信息 |
| `poe2 过滤器` | 打开白菜工坊 |

文件位置：`F:\输出结果\快捷短语清单.xlsx`

## 7. 反模式清单

| ❌ 不要这样做 | ✅ 应该这样做 |
|------------|------------|
| 查物价时自己编造数据 | 必须调 MCP 工具，数据来自 poe.ninja |
| 查技能时不注明版本 | 标注"基于 0.5.0 PoB2 数据" |
| 做攻略页面不标来源 | 页面注明 Maxroll 原文链接 |
| 装备效果凭记忆写 | 调 MCP search_uniques 查准确词缀 |
| 天赋效果自己概括 | 调 search_notables/keystones 查原始数据 |
| 一次性把所有 MCP 工具都调一遍 | 只调用户问题相关的工具 |
| 中英文混杂在描述里 | 描述全中文，英文只放在括号中 |
| 不确定版本时硬说"当前版本" | 标注"待核实版本" |
