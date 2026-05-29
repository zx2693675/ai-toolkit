"""
PoB2 数据文件下载与解析（使用 Git Blob API 绕过文件大小限制）
"""
import httpx
import json
import base64
import os
import re
from slpp import slpp as lua_parser

DATA_DIR = os.path.join(os.path.dirname(__file__), "data")
_client = httpx.Client(timeout=30)


def get_sha(url: str) -> str:
    """Get file SHA from GitHub Contents API"""
    r = _client.get(url, params={"ref": "dev"})
    r.raise_for_status()
    return r.json()["sha"]


def download_blob(sha: str) -> str:
    """Download file content via Git Blob API"""
    r = _client.get(
        f"https://api.github.com/repos/PathOfBuildingCommunity/PathOfBuilding-PoE2/git/blobs/{sha}"
    )
    r.raise_for_status()
    return base64.b64decode(r.json()["content"]).decode("utf-8")


def list_directory(url: str) -> list[dict]:
    """List directory contents via GitHub API"""
    r = _client.get(url, params={"ref": "dev"})
    r.raise_for_status()
    return r.json()


def parse_lua_table(text: str) -> dict:
    """Parse Lua table syntax"""
    text = text.strip()
    lines = text.split("\n")
    text = "\n".join(l for l in lines if not l.strip().startswith("--"))
    text = text.strip()
    if text.startswith("return "):
        text = text[7:]
    return lua_parser.decode(text)


def download_gems():
    """Download and parse Gems.lua"""
    print("Downloading Gems.lua...")
    url = ("https://api.github.com/repos/PathOfBuildingCommunity/"
           "PathOfBuilding-PoE2/contents/src/Data/Gems.lua")
    sha = get_sha(url)
    content = download_blob(sha)
    print(f"  {len(content)} bytes")

    print("Parsing Lua...")
    gems = parse_lua_table(content)

    skills, supports = [], []
    for gem_id, g in gems.items():
        if not isinstance(g, dict):
            continue
        tags = g.get("tags", {})
        is_support = tags.get("support", False)
        rec = {
            "id": gem_id,
            "name": g.get("name", ""),
            "type": g.get("gemType", ""),
            "tags": g.get("tagString", ""),
            "reqStr": g.get("reqStr", 0),
            "reqDex": g.get("reqDex", 0),
            "reqInt": g.get("reqInt", 0),
            "tier": g.get("Tier", 99),
            "maxLevel": g.get("naturalMaxLevel", 20),
            "grantedEffectId": g.get("grantedEffectId", ""),
            "weapons": g.get("weaponRequirements", ""),
            "gemFamily": g.get("gemFamily", ""),
            "isSupport": is_support,
        }
        (supports if is_support else skills).append(rec)

    result = {"skills": skills, "support_gems": supports}
    print(f"  Skills: {len(skills)}, Supports: {len(supports)}")

    os.makedirs(DATA_DIR, exist_ok=True)
    with open(os.path.join(DATA_DIR, "gems.json"), "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    return result


def download_uniques():
    """Download and parse all unique item files"""
    print("\nDownloading Uniques...")
    base_url = ("https://api.github.com/repos/PathOfBuildingCommunity/"
                "PathOfBuilding-PoE2/contents/src/Data/Uniques")
    files = list_directory(base_url)
    all_items = []

    for f in files:
        if f["type"] != "file" or not f["name"].endswith(".lua"):
            continue
        name = f["name"]
        print(f"  {name}...")
        content = download_blob(f["sha"])
        slot = name.replace(".lua", "")

        # Parse text format
        cleaned = "\n".join(l for l in content.split("\n")
                            if not l.strip().startswith("--"))
        entries = re.findall(r'\[\[\s*(.*?)\s*\]\]', cleaned, re.DOTALL)

        for entry in entries:
            lines = entry.strip().split("\n")
            if not lines:
                continue
            item = {
                "name": lines[0].strip(),
                "baseType": lines[1].strip() if len(lines) > 1 else "",
                "slot": slot,
                "level": "",
                "league": "",
                "variants": [],
                "mods": [],
            }
            for line in lines[2:]:
                line = line.strip()
                if not line:
                    continue
                if line.startswith("Variant:"):
                    item["variants"].append(line.replace("Variant:", "").strip())
                elif line.startswith("League:"):
                    item["league"] = line.replace("League:", "").strip()
                elif line.startswith("Requires Level"):
                    item["level"] = line.replace("Requires Level", "").strip()
                elif line.startswith("Implicits:"):
                    pass  # skip
                else:
                    item["mods"].append(line)
            all_items.append(item)

        print(f"    -> {len(entries)} items")

    print(f"  Total: {len(all_items)}")
    path = os.path.join(DATA_DIR, "uniques.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(all_items, f, ensure_ascii=False, indent=2)
    return all_items


def download_bases():
    """Download base item types"""
    print("\nDownloading base item types...")
    base_url = ("https://api.github.com/repos/PathOfBuildingCommunity/"
                "PathOfBuilding-PoE2/contents/src/Data/Bases")
    files = list_directory(base_url)
    all_bases = []

    for f in files:
        if f["type"] != "file" or not f["name"].endswith(".lua"):
            continue
        print(f"  {f['name']}...")
        content = download_blob(f["sha"])
        data = parse_lua_table(content)
        if isinstance(data, dict):
            for key, val in data.items():
                if isinstance(val, dict):
                    val["_id"] = key
                    all_bases.append(val)

    path = os.path.join(DATA_DIR, "bases.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(all_bases, f, ensure_ascii=False, indent=2)
    print(f"  Total: {len(all_bases)}")
    return all_bases


def download_skill_stats():
    """Download SkillStatMap for skill effect details"""
    print("\nDownloading SkillStatMap.lua...")
    url = ("https://api.github.com/repos/PathOfBuildingCommunity/"
           "PathOfBuilding-PoE2/contents/src/Data/SkillStatMap.lua")
    try:
        sha = get_sha(url)
        content = download_blob(sha)
        data = parse_lua_table(content)
        path = os.path.join(DATA_DIR, "skill_stats.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        print(f"  {len(content)} bytes")
        return data
    except Exception as e:
        print(f"  Failed: {e}")
        return None


def download_skills_dir():
    """Download Skills subdirectory (skill effect data)"""
    print("\nDownloading Skills data...")
    base_url = ("https://api.github.com/repos/PathOfBuildingCommunity/"
                "PathOfBuilding-PoE2/contents/src/Data/Skills")
    try:
        files = list_directory(base_url)
        combined = {}
        for f in files:
            if f["type"] != "file" or not f["name"].endswith(".lua"):
                continue
            print(f"  {f['name']}...")
            content = download_blob(f["sha"])
            data = parse_lua_table(content)
            if isinstance(data, dict):
                combined[f["name"]] = data
        path = os.path.join(DATA_DIR, "skills_data.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(combined, f, ensure_ascii=False, indent=2)
        print(f"  Files: {len(combined)}")
        return combined
    except Exception as e:
        print(f"  Failed: {e}")
        return None


if __name__ == "__main__":
    gems = download_gems()
    uniques = download_uniques()
    bases = download_bases()
    # Optional extras
    download_skill_stats()
    download_skills_dir()
    print("\n✅ All done!")
