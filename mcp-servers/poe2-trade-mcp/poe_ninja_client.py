"""
poe.ninja API 客户端 — PoE2 通货汇率查询
"""

import httpx
from datetime import datetime, timezone
from typing import Optional

BASE_URL = "https://poe.ninja/poe2/api/economy/exchange/current/overview"
INDEX_STATE_URL = "https://poe.ninja/poe2/api/data/index-state"

_http_client: Optional[httpx.Client] = None
_cache = {}  # simple TTL cache


def _get_client() -> httpx.Client:
    global _http_client
    if _http_client is None:
        _http_client = httpx.Client(timeout=15.0)
    return _http_client


def get_available_leagues() -> list[dict]:
    """获取可用联赛列表"""
    r = _get_client().get(INDEX_STATE_URL)
    r.raise_for_status()
    data = r.json()
    leagues = []
    for entry in data.get("economyLeagues", []):
        leagues.append({
            "name": entry["name"],
            "url": entry["url"],
            "hardcore": entry["hardcore"],
            "active": entry.get("indexed", False) is False,
        })
    for entry in data.get("oldEconomyLeagues", []):
        leagues.append({
            "name": entry["name"],
            "url": entry["url"],
            "hardcore": entry["hardcore"],
            "active": False,
        })
    return leagues


def get_currency_rates(league: str = "Standard", currency_type: str = "Currency") -> dict:
    """
    获取通货汇率数据
    - currency_type: "Currency" 或 "Fragment"
    返回: { "lines": [...], "rates": {...}, "items": [...] }
    """
    r = _get_client().get(BASE_URL, params={
        "league": league,
        "type": currency_type,
    })
    r.raise_for_status()
    data = r.json()

    result = {
        "lines": data.get("lines", []),
        "items": data.get("core", {}).get("items", []),
        "rates": data.get("core", {}).get("rates", {}),
        "primary": data.get("core", {}).get("primary", "divine"),
        "secondary": data.get("core", {}).get("secondary", "chaos"),
    }

    # Build item lookup
    item_map = {}
    for item in result["items"]:
        item_map[item["id"]] = item["name"]

    # Decorate lines with names and chaos values
    divine_in_chaos = result["rates"].get("chaos", 1.0)
    for line in result["lines"]:
        line["name"] = item_map.get(line["id"], line["id"])
        line["chaosValue"] = round(line["primaryValue"] * divine_in_chaos, 4)
        line["divineValue"] = round(line["primaryValue"], 6)

    return result


def get_league_info() -> dict:
    """获取当前赛季概览"""
    leagues = get_available_leagues()
    active = [l for l in leagues if l["active"]]
    return {
        "current_leagues": active,
        "all_leagues": leagues,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


def format_currency_report(data: dict) -> str:
    """格式化通货报告为可读文本"""
    lines = data.get("lines", [])
    if not lines:
        return "暂无通货数据"

    # Sort by chaos value descending
    sorted_lines = sorted(lines, key=lambda x: x.get("chaosValue", 0), reverse=True)

    report = []
    report.append("💎 PoE2 通货汇率")
    report.append(f"基准: 1 Divine = {data['rates'].get('chaos', '?')} Chaos")
    report.append(f"时间: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}")
    report.append("─" * 40)

    for line in sorted_lines[:20]:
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

        if chaos >= 1:
            report.append(f"  {name:<24} {chaos:>8.2f}c{change_str}")
        elif chaos >= 0.01:
            report.append(f"  {name:<24} {chaos*100:>6.2f}c (×100){change_str}")
        else:
            report.append(f"  {name:<24} {divine*1000:>8.4f}m{change_str}")

    if len(sorted_lines) > 20:
        report.append(f"  ... 还有 {len(sorted_lines)-20} 种通货")

    return "\n".join(report)


def search_currency(data: dict, query: str) -> list[dict]:
    """在通货数据中搜索，支持中英文"""
    q = query.lower().strip()

    # Load translations
    import json, os
    trans_path = os.path.join(os.path.dirname(__file__), "translations.json")
    trans = {}
    if os.path.exists(trans_path):
        with open(trans_path, encoding="utf-8") as f:
            trans = json.load(f).get("currency", {})

    matched = []
    for line in data.get("lines", []):
        name = line.get("name", line["id"]).lower()
        # Check English name
        if q in name:
            matched.append(line)
            continue
        # Check Chinese names
        eng_name = line.get("name", line["id"])
        if eng_name in trans:
            cn = trans[eng_name]
            if q in cn.get("zh_cn", "").lower() or q in cn.get("zh_tw", "").lower():
                matched.append(line)
                continue
        # Check id
        if q in line["id"].lower():
            matched.append(line)
            continue

    return matched
