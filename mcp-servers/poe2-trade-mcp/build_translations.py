"""
从 poe2db.tw 抓取简/繁中文技能译名，构建映射表
"""
import httpx
import json
import re
import os

DATA_DIR = os.path.join(os.path.dirname(__file__), "data")
HEADERS = {"User-Agent": "Mozilla/5.0"}

_client = httpx.Client(timeout=15, headers=HEADERS)

def fetch_skill_names(url: str) -> list[tuple[str, int]]:
    """从 poe2db 页面提取技能名列表（按页面顺序）"""
    r = _client.get(url)
    r.raise_for_status()
    text = r.text

    # Find the table section after "技能宝石 宝石/355" or "Skill Gems Gem/359"
    # The names are in format: "Name (Tier)" or "名字 (Tier)"
    pattern = r'(?:名字|Name)\s+(.+?)<' if 'Name' in text else r'(?:名字|Name)\s+(.+?)<'

    # Simpler: extract from the content after the gem summary section
    # Find the start of the list (after "Skill Gems Gem/359" or similar)
    start_markers = ["Gem/359", "宝石/355"]
    start = 0
    for m in start_markers:
        pos = text.find(m)
        if pos > 0:
            start = pos + 50
            break

    content = text[start:]

    # Match patterns like: "闪电箭矢 (1)" or "Lightning Arrow (1)"
    # Followed by tags
    results = []
    for match in re.finditer(r'>([^<>\n]+?)\s*\((\d+)\)\s*<', content):
        name = match.group(1).strip()
        tier = int(match.group(2))
        # Filter out markup/crap
        if name and len(name) < 50 and not name.startswith('<') and not name.startswith('&'):
            results.append((name, tier))

    return results


def build_translation_map():
    """Build Chinese-English mapping for skill gems"""
    print("Fetching English skill names...")
    en_names = fetch_skill_names("https://poe2db.tw/us/Skill_Gems")
    print(f"  Found {len(en_names)} English skills")

    print("Fetching Chinese (simplified) skill names...")
    cn_names = fetch_skill_names("https://poe2db.tw/cn/Skill_Gems")
    print(f"  Found {len(cn_names)} Chinese skills")

    print("Fetching Chinese (traditional) skill names...")
    tw_names = fetch_skill_names("https://poe2db.tw/tw/Skill_Gems")
    print(f"  Found {len(tw_names)} Traditional Chinese skills")

    # Map by index (same order on both pages)
    zh_cn = {}
    zh_tw = {}

    min_len = min(len(en_names), len(cn_names))
    for i in range(min_len):
        en = en_names[i][0]
        cn = cn_names[i][0]
        if en != cn:  # Only add if different (exclude numbers/pure tags)
            # Skip entries that look like tags/categories rather than skill names
            if en[0].isupper() and not cn[0].isascii():
                zh_cn[en] = cn

    min_len_tw = min(len(en_names), len(tw_names))
    for i in range(min_len_tw):
        en = en_names[i][0]
        tw = tw_names[i][0]
        if en != tw and en[0].isupper() and not tw[0].isascii():
            zh_tw[en] = tw

    print(f"\n简体中文映射: {len(zh_cn)} 条")
    print(f"繁体中文映射: {len(zh_tw)} 条")

    # Print some samples
    print("\n示例:")
    en_samples = ["Lightning Arrow", "Spiral Volley", "Siege Cascade", "Whirling Assault", "Ice Nova", "Arc", "Fireball"]
    for en in en_samples:
        cn = zh_cn.get(en, "?")
        tw = zh_tw.get(en, "?")
        print(f"  {en} → 简:{cn} 繁:{tw}")

    # Save
    os.makedirs(DATA_DIR, exist_ok=True)
    path = os.path.join(DATA_DIR, "skill_translations.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"zh_cn": zh_cn, "zh_tw": zh_tw}, f, ensure_ascii=False, indent=2)
    print(f"\n已保存到 {path}")


if __name__ == "__main__":
    build_translation_map()
