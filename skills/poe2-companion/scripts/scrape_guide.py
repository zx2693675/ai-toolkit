"""
Maxroll 攻略爬取 → 结构化 JSON
用法: python scrape_guide.py <URL>
输出: 结构化 JSON 到 stdout（或 -o 指定文件）
"""
import sys, json, re, os
from datetime import datetime

# 此脚本输出结构化 JSON 供 gen_html.py 使用
# 由于页面内容是 JS 渲染的，爬取由 AI 通过 browser/browse_page 完成
# 此脚本负责将爬取的文本转为结构化数据

def extract_guide_from_text(text: str) -> dict:
    """从 maxroll 页面文本中提取结构化攻略数据"""

    guide = {
        "meta": {"title": "", "author": "", "version": "", "updated": "", "url": ""},
        "skills": [],
        "passives": [],
        "gear": [],
        "ascendancy": {"name": "", "nodes": []},
        "rotation": {"clearing": [], "bossing": []},
        "phases": [],
        "notes": []
    }

    # 提取元信息
    title_m = re.search(r'([^|]+)\s*\|', text)
    if title_m: guide["meta"]["title"] = title_m.group(1).strip()

    author_m = re.search(r'by\s+(\w+)', text)
    if author_m: guide["meta"]["author"] = author_m.group(1)

    ver_m = re.search(r'Return of the Ancients\s+([\d.]+)', text)
    if ver_m: guide["meta"]["version"] = ver_m.group(1)

    date_m = re.search(r'Last Updated:\s*(\w+\s+\d+,\s+\d+)', text)
    if date_m: guide["meta"]["updated"] = date_m.group(1)

    return guide


def extract_guide_from_browser(page_title: str, page_text: str) -> dict:
    """AI 在获取页面内容后，用 LLM 提取结构化数据。
    此函数提供 JSON 结构规范。
    """
    # 实际调用由 AI 通过 LLM 完成，遵循以下 JSON Schema:
    schema = {
        "guide": {
            "meta": {"title": "str", "author": "str", "version": "str", "updated": "str", "url": "str"},
            "skills": [
                {"name_cn": "str", "name_en": "str", "type": "str",
                 "level": "int(等级)", "description": "str",
                 "supports": ["辅助宝石名称"]}
            ],
            "passives": [
                {"name_cn": "str", "name_en": "str", "type": "notable|keystone|ascendancy",
                 "order": "int(加点顺序)", "description": "str"}
            ],
            "gear": [
                {"slot": "str", "name_cn": "str", "name_en": "str",
                 "level": "int|str", "stats": ["词缀说明"]}
            ],
            "ascendancy": {
                "name": "str", "nodes": [{"name_cn": "str", "name_en": "str", "description": "str"}]
            },
            "rotation": {
                "clearing": ["步骤说明str"],
                "bossing": ["步骤说明str"]
            },
            "phases": [
                {"level": "str(等级范围)", "focus": "str",
                 "skills": ["技能"], "gear": ["装备目标"], "tip": "str"}
            ],
            "notes": ["注意事项str"]
        }
    }
    return {"_schema": schema, "_note": "由 AI 调用 LLM 从页面文本中提取"}


if __name__ == "__main__":
    url = sys.argv[1] if len(sys.argv) > 1 else ""
    if not url:
        print(json.dumps({"error": "请提供 Maxroll 攻略 URL"}, ensure_ascii=False))
        sys.exit(1)

    # 输出占位结构
    result = {"url": url, "scraped_at": datetime.now().isoformat(), "guide": {}}
    print(json.dumps(result, ensure_ascii=False, indent=2))
