"""
PoE2 Trade MCP Server — Phase 3

工具:
- get_currency_prices  — 通货汇率查询
- search_currency      — 搜索通货价格
- get_price_trend      — 通货7日走势
- get_league_info      — 赛季信息
- search_skills        — 搜索技能宝石
- search_supports      — 搜索辅助宝石
- get_support_options  — 技能辅助宝石搭配
- search_uniques       — 搜索暗金装备
- get_uniques_by_slot  — 按部位查看暗金
- search_notables      — 搜索天赋 Notable 节点
- search_keystones     — 搜索核心天赋 (Keystone)
- get_ascendancy_nodes — 查看升华天赋树
"""

import json
import os
import sys
from typing import Any

# 自动切换到脚本所在目录，避免依赖 MCP 宿主设置工作目录
_SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
os.chdir(_SCRIPT_DIR)
sys.path.insert(0, _SCRIPT_DIR)

from mcp.server.fastmcp import FastMCP
import poe_ninja_client as api
import item_db
import passive_db

# Create MCP server
mcp = FastMCP("PoE2 Trade", instructions="流放之路2 全数据查询 — 通货/技能/暗金，支持中/英/繁")

# Cache
_cache: dict[str, Any] = {}
_CACHE_TTL = 300  # 5 minutes


def _get_cached(key: str, fetcher):
    """Simple TTL cache"""
    now = __import__("time").time()
    if key in _cache:
        entry = _cache[key]
        if now - entry["time"] < _CACHE_TTL:
            return entry["data"]
    data = fetcher()
    _cache[key] = {"data": data, "time": now}
    return data


@mcp.tool(description="查询当前联赛所有通货的混沌石汇率。支持可选联赛参数。")
def get_currency_prices(league: str = "Standard") -> str:
    """
    获取当前所有通货的混沌石(Chaos Orb)汇率。

    Args:
        league: 联赛名称，默认 Standard。也可用 Hardcore。
    """
    try:
        data = _get_cached(f"currency_{league}", lambda: api.get_currency_rates(league))
        return api.format_currency_report(data)
    except Exception as e:
        return f"查询失败: {str(e)}"


@mcp.tool(description="搜索指定通货的价格，支持中文/英文/繁体。例如: 神圣石、Divine、混沌石")
def search_currency(query: str, league: str = "Standard") -> str:
    """
    按名称搜索通货价格，支持中/英/繁。

    Args:
        query: 搜索关键词（通货名称，支持中文或英文）
        league: 联赛名称，默认 Standard
    """
    try:
        data = _get_cached(f"currency_{league}", lambda: api.get_currency_rates(league))
        results = api.search_currency(data, query)

        if not results:
            return f"未找到匹配 '{query}' 的通货。"

        lines = []
        for line in results:
            name = line.get("name", line["id"])
            chaos = line.get("chaosValue", 0)
            divine = line.get("divineValue", 0)
            change = line.get("sparkline", {}).get("totalChange")
            change_str = ""
            if change is not None:
                if change > 0:
                    change_str = f" 📈+{change:.1f}%"
                elif change < 0:
                    change_str = f" 📉{change:.1f}%"
                else:
                    change_str = " ➡️0%"

            if chaos >= 0.1:
                lines.append(f"  {name}: {chaos:.2f}c{change_str}")
            elif chaos >= 0.001:
                lines.append(f"  {name}: {divine*1000:.4f}m ({chaos*100:.4f}c×100){change_str}")
            else:
                lines.append(f"  {name}: {divine:.6f} divine{change_str}")

        return f"🔍 搜索结果 — {league}\n" + "\n".join(lines)
    except Exception as e:
        return f"搜索失败: {str(e)}"


@mcp.tool(description="查看指定通货的7日价格走势")
def get_price_trend(currency_name: str, league: str = "Standard") -> str:
    """
    查看指定通货的7日价格走势。

    Args:
        currency_name: 通货名称（英/中）
        league: 联赛名称，默认 Standard
    """
    try:
        data = _get_cached(f"currency_{league}", lambda: api.get_currency_rates(league))
        results = api.search_currency(data, currency_name)

        if not results:
            return f"未找到匹配 '{currency_name}' 的通货。"

        line = results[0]
        name = line.get("name", line["id"])
        spark = line.get("sparkline", {})
        change = spark.get("totalChange", 0)
        data_points = spark.get("data", [])

        # Build visual sparkline (simple text bar)
        if data_points:
            min_v = min(data_points)
            max_v = max(data_points)
            rng = max_v - min_v if max_v != min_v else 1
            bar_chars = "▁▂▃▄▅▆▇█"
            bars = ""
            for v in data_points:
                idx = int((v - min_v) / rng * (len(bar_chars) - 1))
                bars += bar_chars[idx]

            output = [
                f"📊 {name} 价格走势 (7日)",
                f"  {bars}",
                f"  总变化: {change:+.1f}%",
                f"  数据点: {len(data_points)}",
                f"  当前价: {line.get('chaosValue', 0):.2f}c / {line.get('divineValue', 0):.6f} divine",
            ]
        else:
            output = [f"📊 {name} — 暂无走势数据"]

        return "\n".join(output)
    except Exception as e:
        return f"查询走势失败: {str(e)}"


@mcp.tool(description="查看PoE2当前可用联赛信息")
def get_league_info() -> str:
    """获取当前赛季及历史赛季概览"""
    try:
        info = _get_cached("league_info", api.get_league_info)
        lines = ["🌍 PoE2 联赛概览", "─" * 30, ""]
        lines.append("【当前赛季】")
        for league in info["current_leagues"]:
            hc = "⚰️ HC" if league["hardcore"] else "  "
            lines.append(f"  {hc} {league['name']}")
        lines.append("")
        lines.append("【历史赛季】")
        for league in info["all_leagues"]:
            if not league["active"]:
                hc = "⚰️ " if league["hardcore"] else "  "
                lines.append(f"  {hc} {league['name']}")
        return "\n".join(lines)
    except Exception as e:
        return f"查询赛季信息失败: {str(e)}"


# ==================== Phase 2: Skills / Items ====================

@mcp.tool(description="搜索技能宝石，支持中英文。例如: Lightning Arrow、闪电箭、冰霜新星")
def search_skills(query: str) -> str:
    """
    搜索主动技能宝石信息。

    Args:
        query: 技能名称（支持英文或中文简/繁）
    """
    try:
        results = item_db.search_skills(query)
        if not results:
            return f"未找到匹配 '{query}' 的技能宝石。"

        lines = [f"🔍 技能宝石搜索 — '{query}'"]
        lines.append("─" * 35)
        for s in results:
            name = item_db.t(s['name'])
            lines.append(f"  {name:<35} {s['type']}")
            lines.append(f"  标签: {s['tags']}")
            lines.append(f"  需求: S{s['reqStr']}/D{s['reqDex']}/I{s['reqInt']}  最大等级: {s['maxLevel']}")
            if s.get("weapons"):
                lines.append(f"  武器: {s['weapons']}")
            lines.append("")
        return "\n".join(lines)
    except Exception as e:
        return f"查询失败: {str(e)}"


@mcp.tool(description="搜索辅助宝石，支持中英文。例如: 多重投射、Volley、元素集中")
def search_supports(query: str) -> str:
    """
    搜索辅助宝石信息。

    Args:
        query: 辅助宝石名称
    """
    try:
        results = item_db.search_supports(query)
        if not results:
            return f"未找到匹配 '{query}' 的辅助宝石。"

        lines = [f"🔍 辅助宝石搜索 — '{query}'"]
        lines.append("─" * 35)
        for s in results:
            name = item_db.t(s['name'])
            lines.append(f"  {name:<35} 辅助")
            lines.append(f"  标签: {s['tags']}")
            lines.append(f"  需求: S{s['reqStr']}/D{s['reqDex']}/I{s['reqInt']}")
            if s.get("gemFamily"):
                lines.append(f"  家族: {s['gemFamily']}")
            lines.append("")
        return "\n".join(lines)
    except Exception as e:
        return f"查询失败: {str(e)}"


@mcp.tool(description="查看指定技能的可用辅助宝石搭配推荐")
def get_support_options(skill_name: str) -> str:
    """
    查看某技能的推荐/可用辅助宝石。

    Args:
        skill_name: 技能名称（英文）
    """
    try:
        results = item_db.find_compatible_supports(skill_name)
        if not results:
            return f"未找到技能 '{skill_name}' 或暂无匹配辅助宝石。"

        sk_name = item_db.t(skill_name)
        lines = [f"⚡ {sk_name} 相容辅助宝石推荐"]
        lines.append("─" * 45)
        for r in results:
            sup_name = item_db.t(r['name'])
            lines.append(f"  {sup_name:<30} 匹配度: {r['match_score']}")
            lines.append(f"  匹配标签: {r['matched_tags']}")
            lines.append("")
        return "\n".join(lines)
    except Exception as e:
        return f"查询失败: {str(e)}"


@mcp.tool(description="搜索暗金装备，支持名称和部位筛选。例如: Headhunter、猎首、戒指、胸甲")
def search_uniques(query: str = "", slot: str = "") -> str:
    """
    搜索暗金(Unique)装备。

    Args:
        query: 装备名称（支持英文或中文）
        slot: 部位筛选，可选: amulet/belt/body/boots/bow/crossbow/flask/gloves/helmet/jewel/mace/quiver/ring/sceptre/shield/spear/staff/wand
    """
    try:
        results = item_db.search_uniques(query, slot=slot)
        if not results:
            return f"未找到匹配的暗金装备。"

        lines = [f"🔍 暗金装备 — {query or '全部'}{f' [{slot}]' if slot else ''}"]
        lines.append(f"共 {len(results)} 件")
        lines.append("─" * 45)
        for item in results:
            lines.append(item_db.format_unique(item))
            lines.append("")
        return "\n".join(lines)
    except Exception as e:
        return f"查询失败: {str(e)}"


@mcp.tool(description="查看指定部位的暗金装备列表。例如: helmet、ring、body")
def get_uniques_by_slot(slot: str) -> str:
    """
    按部位查看所有暗金装备。

    Args:
        slot: 装备部位
    """
    try:
        results = item_db.get_uniques_by_slot(slot)
        lines = [f"📋 [{slot}] 暗金装备列表 ({len(results)} 件)"]
        lines.append("─" * 35)
        for item in results:
            name = item["name"]
            bt = f"({item['baseType']})" if item.get("baseType") else ""
            lines.append(f"  {name:<28} {bt}")
        return "\n".join(lines)
    except Exception as e:
        return f"查询失败: {str(e)}"


# ==================== Phase 3: Passive Tree ====================

@mcp.tool(description="搜索天赋树 Notable 节点，支持中英文关键词。例如: 闪电、bow、投射物")
def search_notables(query: str) -> str:
    """
    搜索 Notable 天赋节点。

    Args:
        query: 关键词（英文或中文）
    """
    try:
        results = passive_db.search_notables(query)
        if not results:
            return f"未找到匹配 '{query}' 的 Notable 节点。"

        lines = [f"🔍 Notable 节点 — '{query}' ({len(results)} 个)"]
        lines.append("─" * 45)
        for n in results:
            lines.append(f"  ⭐ {n['name']}")
            for s in n.get("stats", [])[:2]:
                lines.append(f"    {s.replace(chr(92)+'n', ' ')}")
            lines.append("")
        return "\n".join(lines)
    except Exception as e:
        return f"查询失败: {str(e)}"


@mcp.tool(description="搜索或列出核心天赋(Keystone)。例如: Zealot's Oath、必中、免暴")
def search_keystones(query: str = "") -> str:
    """
    搜索或列出所有 Keystone 核心天赋。

    Args:
        query: 可选关键词过滤
    """
    try:
        results = passive_db.search_keystones(query)
        if not results:
            return f"未找到匹配 '{query}' 的 Keystone。"

        lines = [f"🔑 Keystone 核心天赋 ({len(results)} 个)"]
        lines.append("─" * 45)
        for n in results:
            lines.append(f"  🔑 {n['name']}")
            for s in n.get("stats", [])[:3]:
                lines.append(f"    {s.replace(chr(92)+'n', ' ')}")
            lines.append("")
        return "\n".join(lines)
    except Exception as e:
        return f"查询失败: {str(e)}"


@mcp.tool(description="查看指定升华职业的天赋树节点。例如: Deadeye、Titan、Martial Artist")
def get_ascendancy_nodes(ascendancy_name: str) -> str:
    """
    查看升华职业的所有天赋节点。

    Args:
        ascendancy_name: 升华名称（英文）
    """
    try:
        results = passive_db.get_ascendancy_nodes(ascendancy_name)
        if not results:
            avail = passive_db.get_all_ascendancies()
            return f"未找到升华 '{ascendancy_name}'。可用升华: {', '.join(avail)}"

        lines = [f"🌟 {ascendancy_name} 升华天赋树"]
        lines.append("─" * 45)
        for n in results:
            name = n["name"]
            lines.append(f"  ⭐ {name}")
            for s in n.get("stats", [])[:3]:
                lines.append(f"    {s.replace(chr(92)+'n', ' ')}")
            lines.append("")
        return "\n".join(lines)
    except Exception as e:
        return f"查询失败: {str(e)}"


if __name__ == "__main__":
    mcp.run(transport="stdio")
