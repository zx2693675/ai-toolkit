"""
Phase 2 — 技能/装备/辅助宝石数据库
基于 PoB2 社区数据文件 (已转 JSON)
"""
import json
import os
import re

DATA_DIR = os.path.join(os.path.dirname(__file__), "data")

# Lazy load
_gems = None
_uniques = None
_trans = None


def _load_translations():
    global _trans
    if _trans is None:
        path = os.path.join(DATA_DIR, "skill_translations.json")
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                _trans = json.load(f)
        else:
            _trans = {"zh_cn": {}, "zh_tw": {}}
    return _trans


def t(en_name: str) -> str:
    """Translate English name to Chinese if available"""
    trans = _load_translations()
    cn = trans.get("zh_cn", {}).get(en_name)
    return f"{en_name} ({cn})" if cn else en_name


def _load_gems():
    global _gems
    if _gems is None:
        path = os.path.join(DATA_DIR, "gems.json")
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                _gems = json.load(f)
        else:
            _gems = {"skills": [], "support_gems": []}
    return _gems


def _load_uniques():
    global _uniques
    if _uniques is None:
        path = os.path.join(DATA_DIR, "uniques.json")
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                _uniques = json.load(f)
        else:
            _uniques = []
    return _uniques


# ===== Skill Gems =====

def _build_cn_lookup() -> dict:
    """Build reverse lookup: Chinese name -> English name"""
    trans = _load_translations()
    reverse = {}
    for en, cn in trans.get("zh_cn", {}).items():
        reverse[cn.lower()] = en
    for en, cn in trans.get("zh_tw", {}).items():
        reverse[cn.lower()] = en
    return reverse


def _match_name(q: str, name: str) -> bool:
    """Match query against both English and Chinese names"""
    if q in name.lower():
        return True
    cn_lookup = _build_cn_lookup()
    q_lower = q.lower()
    for cn, en in cn_lookup.items():
        if q_lower in cn or q_lower in en.lower():
            if en.lower() in name.lower():
                return True
    # Also match if query contains a Chinese name
    for cn_char in q_lower:
        if ord(cn_char) > 0x4e00:
            # Contains Chinese chars, check reverse
            for cn_name, en_name in cn_lookup.items():
                if q_lower in cn_name and en_name.lower() in name.lower():
                    return True
    return False


def search_skills(query: str, max_results: int = 10) -> list[dict]:
    """Search skill gems by name (case-insensitive), supports 中文"""
    q = query.lower().strip()
    gems = _load_gems()
    results = []
    for s in gems.get("skills", []):
        if _match_name(q, s["name"]) or q in s.get("tags", "").lower():
            results.append(s)
        if len(results) >= max_results:
            break
    return results


def search_supports(query: str, max_results: int = 10) -> list[dict]:
    """Search support gems by name or tag, supports 中文"""
    q = query.lower().strip()
    gems = _load_gems()
    results = []
    for s in gems.get("support_gems", []):
        if _match_name(q, s["name"]) or q in s.get("tags", "").lower() or q in s.get("gemFamily", "").lower():
            results.append(s)
        if len(results) >= max_results:
            break
    return results


def find_compatible_supports(skill_name: str, max_results: int = 15) -> list[dict]:
    """Find support gems compatible with a given skill.
    Based on tag matching between skill and support gems.
    """
    gems = _load_gems()
    # Find the skill
    skill = None
    for s in gems.get("skills", []):
        if s["name"].lower() == skill_name.lower():
            skill = s
            break
    if not skill:
        return []

    # Parse skill tags
    skill_tags = set(t.strip().lower() for t in skill.get("tags", "").split(",") if t.strip())

    # Score support gems by tag overlap
    scored = []
    for sup in gems.get("support_gems", []):
        sup_tags = set(t.strip().lower() for t in sup.get("tags", "").split(",") if t.strip())
        overlap = skill_tags & sup_tags
        if overlap:
            scored.append({
                "name": sup["name"],
                "match_score": len(overlap),
                "matched_tags": ", ".join(sorted(overlap)),
                "tags": sup.get("tags", ""),
                "gemFamily": sup.get("gemFamily", ""),
            })

    scored.sort(key=lambda x: -x["match_score"])
    return scored[:max_results]


def format_skill_info(skill: dict) -> str:
    """Format a skill record for display"""
    name = t(skill["name"])
    return (f"{name}  ({skill['type']})\n"
            f"  标签: {skill['tags']}\n"
            f"  需求: Str {skill['reqStr']} / Dex {skill['reqDex']} / Int {skill['reqInt']}\n"
            f"  最大等级: {skill['maxLevel']}\n"
            f"  武器需求: {skill.get('weapons', '无') or '无'}")


def format_support_info(sup: dict) -> str:
    """Format a support gem record"""
    name = t(sup["name"])
    info = (f"{name}  (辅助宝石)\n"
            f"  标签: {sup['tags']}\n"
            f"  需求: Str {sup['reqStr']} / Dex {sup['reqDex']} / Int {sup['reqInt']}")
    if sup.get("gemFamily"):
        info += f"\n  家族: {sup['gemFamily']}"
    return info


# ===== Uniques =====

def search_uniques(query: str, slot: str = "", max_results: int = 10) -> list[dict]:
    """Search unique items by name or base type"""
    q = query.lower().strip()
    sl = slot.lower().strip()
    items = _load_uniques()
    results = []

    for item in items:
        if q and q not in item["name"].lower() and q not in item.get("baseType", "").lower():
            continue
        if sl and sl != item.get("slot", "").lower():
            continue
        results.append(item)
        if len(results) >= max_results:
            break
    return results


def get_uniques_by_slot(slot: str, max_results: int = 20) -> list[dict]:
    """Get unique items by equipment slot"""
    return search_uniques("", slot=slot, max_results=max_results)


def format_unique(item: dict) -> str:
    """Format a unique item record for display"""
    lines = [f"{item['name']}"]
    if item.get("baseType"):
        lines[0] += f"  ({item['baseType']})"
    lines[0] += f"  [{item['slot']}]"

    if item.get("level"):
        lines.append(f"  等级需求: {item['level']}")
    if item.get("league"):
        lines.append(f"  赛季: {item['league']}")
    if item.get("variants"):
        lines.append(f"  变体: {', '.join(item['variants'])}")
    if item.get("mods"):
        lines.append("  词缀:")
        for mod in item["mods"][:6]:
            # Strip {tags:...} for readability
            clean = re.sub(r'\{[^}]+\}', '', mod).strip()
            if clean:
                lines.append(f"    · {clean}")
        if len(item["mods"]) > 6:
            lines.append(f"    ... 还有 {len(item['mods'])-6} 条")

    return "\n".join(lines)
