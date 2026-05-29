"""
Phase 3 — 天赋树节点数据库
基于 PoB2 tree.lua (被动技能树 + 升华)
"""
import json
import os

DATA_DIR = os.path.join(os.path.dirname(__file__), "data")
_passive = None


def _load():
    global _passive
    if _passive is None:
        path = os.path.join(DATA_DIR, "passive_nodes.json")
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                _passive = json.load(f)
        else:
            _passive = {"notables": [], "keystones": [], "ascendancy_nodes": []}
    return _passive


def search_notables(query: str, max_results: int = 15) -> list[dict]:
    """Search notable nodes by name or stat text"""
    q = query.lower().strip()
    data = _load()
    results = []
    for node in data.get("notables", []):
        name = node["name"].lower()
        stats = " ".join(node.get("stats", [])).lower()
        if q in name or q in stats:
            results.append(node)
        if len(results) >= max_results:
            break
    return results


def search_keystones(query: str = "") -> list[dict]:
    """Search/list keystone nodes"""
    q = query.lower().strip()
    data = _load()
    results = []
    for node in data.get("keystones", []):
        if not q or q in node["name"].lower() or any(q in s.lower() for s in node.get("stats", [])):
            results.append(node)
    return results


def get_ascendancy_nodes(ascendancy_name: str) -> list[dict]:
    """Get all nodes for a specific ascendancy class"""
    q = ascendancy_name.lower().strip()
    data = _load()
    results = []
    for node in data.get("ascendancy_nodes", []):
        if q in node.get("ascendancy", "").lower():
            results.append(node)
    return results


def get_all_ascendancies() -> list[str]:
    """List all available ascendancy class names"""
    data = _load()
    names = set()
    for node in data.get("ascendancy_nodes", []):
        asc = node.get("ascendancy")
        if asc:
            names.add(asc)
    return sorted(names)


def find_node(name: str) -> dict | None:
    """Find a specific node by exact name match"""
    q = name.lower().strip()
    data = _load()
    for category in ["notables", "keystones", "ascendancy_nodes"]:
        for node in data.get(category, []):
            if node["name"].lower() == q:
                return node
    return None


def format_node(node: dict) -> str:
    """Format a node for display"""
    lines = [f"⭐ {node['name']}"]
    if node.get("ascendancy"):
        lines[0] += f"  [{node['ascendancy']}]"
    if node.get("isMastery"):
        lines[0] += "  [天赋专精]"

    if node.get("stats"):
        lines.append("  效果:")
        for s in node["stats"]:
            # Clean up newlines in stat text
            clean = s.replace("\\n", " ")
            lines.append(f"    · {clean}")

    if node.get("icon"):
        lines.append(f"  图标: {node['icon']}")

    return "\n".join(lines)
