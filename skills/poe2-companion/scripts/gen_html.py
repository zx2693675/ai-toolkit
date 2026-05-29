"""
结构化 JSON → 汉化 HTML 攻略页面
用法: python gen_html.py <input.json> [-o <output.html>]
输出: 汉化 HTML 页面，保存到 F:\输出结果\ 或指定路径
"""
import sys, os, json, re

OUTPUT_DIR = "F:/输出结果"

def load_json(path: str) -> dict:
    with open(path, encoding="utf-8") as f:
        return json.load(f)

def sanitize_filename(name: str) -> str:
    return re.sub(r'[\\/:*?"<>|]', '', name)[:50]

TEMPLATE_PATH = os.path.join(os.path.dirname(__file__), "..", "templates", "guide_template.html")

def _load_template() -> str:
    """从模板文件加载 HTML 模板"""
    path = os.path.abspath(TEMPLATE_PATH)
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            return f.read()
    # 回退：使用简化内联模板
    return """<!DOCTYPE html><html lang="zh-CN"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1.0"><title>__TITLE__</title><style>body{font-family:sans-serif;background:#0b0b12;color:#d0d0e0;max-width:960px;margin:0 auto;padding:1rem}table{width:100%;border-collapse:collapse;font-size:0.8rem}td,th{padding:0.4rem;border-bottom:1px solid #333}.en{color:#888;font-size:0.72rem}</style></head><body><h1 style="color:#c8a84e">__TITLE__</h1><div style="color:#888;font-size:0.78rem">__META__</div>__CONTENT__<hr><div style="text-align:center;color:#666;font-size:0.72rem">基于 __SOURCE__ 攻略</div></body></html>"""


def generate_html(data: dict) -> str:
    guide = data.get("guide", data)
    meta = guide.get("meta", {})
    title = meta.get("title", "PoE2攻略")
    author = meta.get("author", "")
    version = meta.get("version", "0.5.0")
    updated = meta.get("updated", "")
    url = meta.get("url", "")

    sections = []
    sections.append(render_skills(guide.get("skills", [])))
    sections.append(render_passives(guide.get("passives", [])))
    sections.append(render_ascendancy(guide.get("ascendancy", {})))
    sections.append(render_gear(guide.get("gear", [])))
    sections.append(render_phases(guide.get("phases", [])))
    sections.append(render_rotation(guide.get("rotation", {})))
    sections.append(render_notes(guide.get("notes", [])))

    # 构建 meta 字符串
    meta_parts = []
    if author: meta_parts.append(f"作者 {author}")
    meta_parts.append(version)
    if updated: meta_parts.append(f"更新 {updated}")
    meta_str = " · ".join(meta_parts)
    if url: meta_str += f' · <a href="{url}" target="_blank">原文 ↗</a>'

    source = f'<a href="{url}" target="_blank">Maxroll</a>' if url else "Maxroll"

    template = _load_template()
    html = template.replace("__TITLE__", title)
    html = html.replace("__META__", meta_str)
    html = html.replace("__CONTENT__", "\n".join(sections))
    html = html.replace("__SOURCE__", source)
    html = html.replace("__VERSION__", version)
    return html


def render_skills(skills):
    if not skills: return ""
    lines = ['<h2 style="color:var(--accent);margin:1rem 0 0.5rem;font-size:1.05rem">⚔ 技能</h2>',
             '<table><thead><tr><th>等级</th><th>技能</th><th>说明</th></tr></thead><tbody>']
    for s in skills:
        cn = s.get("name_cn",""); en = s.get("name_en",""); desc = s.get("description","")
        lvl = s.get("level","")
        name = f"<strong>{cn}</strong><span class='en'>{en}</span>" if cn and en else f"<strong>{cn or en}</strong>"
        supports_html = ""
        if s.get("supports"):
            supports_html = "<br><span style='color:var(--accent-dim)'>辅助:</span> " + " / ".join(s["supports"][:5])
        lines.append(f"<tr><td>{lvl}</td><td>{name}</td><td>{desc}{supports_html}</td></tr>")
    lines.append("</tbody></table>")
    return "\n".join(lines)


def render_passives(passives):
    if not passives: return ""
    lines = ['<h2 style="color:var(--accent);margin:1rem 0 0.5rem;font-size:1.05rem">🌳 天赋节点</h2>',
             '<table><thead><tr><th>顺序</th><th>节点</th><th>英文</th><th>说明</th></tr></thead><tbody>']
    for p in sorted(passives, key=lambda x: x.get("order", 99)):
        cn = p.get("name_cn",""); en = p.get("name_en",""); desc = p.get("description","")
        order = p.get("order","")
        lines.append(f"<tr><td>{order}</td><td><strong>{cn}</strong></td><td><span class='en'>{en}</span></td><td>{desc}</td></tr>")
    lines.append("</tbody></table>")
    return "\n".join(lines)


def render_gear(gear):
    if not gear: return ""
    lines = ['<h2 style="color:var(--accent);margin:1rem 0 0.5rem;font-size:1.05rem">🛡 装备</h2>',
             '<table><thead><tr><th>部位</th><th>装备</th><th>英文</th><th>说明</th></tr></thead><tbody>']
    for g in gear:
        cn = g.get("name_cn",""); en = g.get("name_en",""); slot = g.get("slot","")
        stats = "; ".join(g.get("stats", [])[:3])
        lines.append(f"<tr><td>{slot}</td><td><strong>{cn}</strong></td><td><span class='en'>{en}</span></td><td>{stats}</td></tr>")
    lines.append("</tbody></table>")
    return "\n".join(lines)


def render_ascendancy(asc):
    if not asc or not asc.get("nodes"): return ""
    lines = [f'<h2 style="color:var(--accent);margin:1rem 0 0.5rem;font-size:1.05rem">⭐ 升华：{asc.get("name","")}</h2>',
             '<table><thead><tr><th>节点</th><th>英文</th><th>说明</th></tr></thead><tbody>']
    for n in asc.get("nodes",[]):
        cn = n.get("name_cn",""); en = n.get("name_en",""); desc = n.get("description","")
        lines.append(f"<tr><td><strong>{cn}</strong></td><td><span class='en'>{en}</span></td><td>{desc}</td></tr>")
    lines.append("</tbody></table>")
    return "\n".join(lines)


def render_rotation(rot):
    if not rot: return ""
    lines = ['<h2 style="color:var(--accent);margin:1rem 0 0.5rem;font-size:1.05rem">🔄 操作循环</h2><div class="grid-2">']
    if rot.get("clearing"):
        lines.append(f'<div class="highlight-box"><div class="hb-title">清图</div>{"".join(f"<div>{i+1}. {s}</div>" for i,s in enumerate(rot["clearing"]))}</div>')
    if rot.get("bossing"):
        lines.append(f'<div class="highlight-box"><div class="hb-title">Boss战</div>{"".join(f"<div>{i+1}. {s}</div>" for i,s in enumerate(rot["bossing"]))}</div>')
    lines.append("</div>")
    return "\n".join(lines)


def render_phases(phases):
    if not phases: return ""
    lines = ['<h2 style="color:var(--accent);margin:1rem 0 0.5rem;font-size:1.05rem">📈 流程阶段</h2><div class="phase-flow">']
    for p in phases:
        lines.append(f'<div class="phase-step"><div class="level">{p.get("level","")}</div><div class="name">{p.get("focus","")}</div><div class="desc">{p.get("tip","")}</div></div>')
    lines.append("</div>")
    return "\n".join(lines)


def render_notes(notes):
    if not notes: return ""
    items = "".join(f"<li>{n}</li>" for n in notes)
    return f'<h2 style="color:var(--accent);margin:1rem 0 0.5rem;font-size:1.05rem">⚠ 注意事项</h2><ul style="font-size:0.82rem;color:var(--text-dim);line-height:1.8;padding-left:1.2rem">{items}</ul>'


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("用法: python gen_html.py <input.json> [-o <output.html>]")
        sys.exit(1)

    input_path = sys.argv[1]
    data = load_json(input_path)
    guide = data.get("guide", data)

    # Determine output path
    if "-o" in sys.argv:
        idx = sys.argv.index("-o")
        output_path = sys.argv[idx + 1]
    else:
        title = guide.get("meta", {}).get("title", "poe2-guide")
        safe = sanitize_filename(title)
        output_path = os.path.join(OUTPUT_DIR, f"{safe}.html")

    html = generate_html(data)
    os.makedirs(os.path.dirname(output_path), exist_ok=True) if os.path.dirname(output_path) else None
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(html)

    print(f"✅ 页面已生成: {output_path}")
