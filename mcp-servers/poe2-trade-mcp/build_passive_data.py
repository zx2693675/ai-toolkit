"""
下载并解析 PoB2 天赋树数据 tree.lua
提取 Notable/Keystone 节点用于 Phase 3 查询
"""
import httpx
import base64
import json
import os
import re
from slpp import slpp as lua_parser

DATA_DIR = os.path.join(os.path.dirname(__file__), "data")
_client = httpx.Client(timeout=60)

# Mapping for Chinese name translation
SKILL_TRANS_PATH = os.path.join(DATA_DIR, "skill_translations.json")


def get_file_sha(repo_path: str) -> str:
    """Get file SHA from GitHub Contents API"""
    r = _client.get(
        f"https://api.github.com/repos/PathOfBuildingCommunity/PathOfBuilding-PoE2/contents/{repo_path}",
        params={"ref": "dev"}
    )
    r.raise_for_status()
    return r.json()["sha"]


def download_blob(sha: str) -> str:
    """Download via Git Blob API"""
    r = _client.get(
        f"https://api.github.com/repos/PathOfBuildingCommunity/PathOfBuilding-PoE2/git/blobs/{sha}"
    )
    r.raise_for_status()
    return base64.b64decode(r.json()["content"]).decode("utf-8")


def parse_limited_lua(text: str, target_keys: list[str] = None) -> dict:
    """
    Parse only specific sections from the large tree.lua to avoid memory issues.
    Returns the full parsed result but only uses the sections we need.
    """
    # Remove comments
    text = re.sub(r'--\[\[.*?\]\]--', '', text, flags=re.DOTALL)
    text = re.sub(r'--[^\n]*', '', text)
    text = text.strip()
    if text.startswith("return "):
        text = text[7:]
    return lua_parser.decode(text)


def build_passive_db():
    """Download tree.lua and extract notable/keystone nodes"""
    print("Downloading tree.lua metadata...")
    sha = get_file_sha("src/TreeData/0_5/tree.lua")

    print(f"Downloading tree.lua (SHA: {sha[:8]}...)...")
    content = download_blob(sha)
    print(f"  Size: {len(content)} bytes")

    # Save raw Lua for reference
    lua_path = os.path.join(DATA_DIR, "tree.lua")
    with open(lua_path, "w", encoding="utf-8") as f:
        f.write(content)
    print(f"  Saved raw Lua to {lua_path}")

    # Parse the entire tree
    print("Parsing Lua (this may take a moment)...")
    tree = parse_limited_lua(content)

    print("\nTree top-level keys:", list(tree.keys())[:20])

    # Extract nodes
    nodes = tree.get("nodes", {})
    print(f"\nTotal nodes: {len(nodes)}")

    # Categorize
    notable_nodes = []
    keystone_nodes = []
    ascendancy_nodes = []
    normal_nodes = []
    socket_nodes = []

    for node_id, node_data in nodes.items():
        if not isinstance(node_data, dict):
            continue

        name = node_data.get("name", "")
        stats = node_data.get("stats", [])
        is_notable = node_data.get("isNotable", False)
        is_keystone = node_data.get("isKeystone", False)
        ascendancy = node_data.get("ascendancyName", "")
        is_mastery = node_data.get("isMastery", False)
        is_multichoice = node_data.get("isMultichoice", False)
        group = node_data.get("group", 0)
        skill = node_data.get("skill", 0)
        icon = node_data.get("icon", "")
        connections = node_data.get("connections", [])

        record = {
            "id": node_id,
            "name": name,
            "stats": stats if isinstance(stats, list) else [],
            "group": group,
            "skill": skill,
            "icon": icon,
            "connCount": len(connections) if isinstance(connections, list) else 0,
        }

        if ascendancy:
            record["ascendancy"] = ascendancy
            ascendancy_nodes.append(record)
        elif is_keystone:
            keystone_nodes.append(record)
        elif is_notable or is_mastery:
            record["isMastery"] = is_mastery
            record["isMultichoice"] = is_multichoice
            notable_nodes.append(record)
        else:
            normal_nodes.append(record)

    print(f"  Notable nodes: {len(notable_nodes)}")
    print(f"  Keystone nodes: {len(keystone_nodes)}")
    print(f"  Ascendancy nodes: {len(ascendancy_nodes)}")
    print(f"  Normal nodes: {len(normal_nodes)}")

    # Build node lookup by name (for duplicate names, keep all)
    name_index = {}
    for node in notable_nodes + keystone_nodes + ascendancy_nodes:
        name_lower = node["name"].lower()
        if name_lower not in name_index:
            name_index[name_lower] = []
        name_index[name_lower].append(node)

    # Save
    os.makedirs(DATA_DIR, exist_ok=True)

    output = {
        "notables": notable_nodes,
        "keystones": keystone_nodes,
        "ascendancy_nodes": ascendancy_nodes,
        "name_index": {k: len(v) for k, v in name_index.items()},
    }

    path = os.path.join(DATA_DIR, "passive_nodes.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)
    print(f"\nSaved to {path}")

    # Samples
    print("\nSample nodes:")
    for node in notable_nodes[:5]:
        stats_preview = "; ".join(node["stats"][:2])
        print(f"  ⭐ {node['name']}: {stats_preview}")


if __name__ == "__main__":
    build_passive_db()
