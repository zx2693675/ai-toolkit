"""
更新 PoB2 游戏数据（技能/暗金/天赋）
从 GitHub 拉取最新数据并转为 JSON
"""
import sys, os, json, base64, httpx
from slpp import slpp as lua_parser

DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "..", "..", "poe2-trade-mcp", "data")
DATA_DIR = os.path.abspath(DATA_DIR)
_client = httpx.Client(timeout=30)

REPO = "PathOfBuildingCommunity/PathOfBuilding-PoE2"
BLOB_API = f"https://api.github.com/repos/{REPO}/git/blobs"
CONTENTS_API = f"https://api.github.com/repos/{REPO}/contents"

def get_sha(path):
    r = _client.get(f"{CONTENTS_API}/{path}", params={"ref": "dev"})
    r.raise_for_status(); return r.json()["sha"]

def download(sha):
    r = _client.get(f"{BLOB_API}/{sha}")
    r.raise_for_status(); return base64.b64decode(r.json()["content"]).decode("utf-8")

def dir_list(path):
    r = _client.get(f"{CONTENTS_API}/{path}", params={"ref": "dev"})
    r.raise_for_status(); return r.json()

def parse_lua(text):
    text=text.strip()
    lines=text.split("\n")
    text="\n".join(l for l in lines if not l.strip().startswith("--"))
    text=text.strip()
    if text.startswith("return "): text=text[7:]
    return lua_parser.decode(text)

def update_gems():
    print("更新技能宝石数据...")
    sha=get_sha("src/Data/Gems.lua")
    content=download(sha)
    gems=parse_lua(content)
    skills, supports=[],[]
    for gid,g in gems.items():
        if not isinstance(g,dict): continue
        tags=g.get("tags",{})
        is_sup=tags.get("support",False)
        rec={"id":gid,"name":g.get("name",""),"type":g.get("gemType",""),
             "tags":g.get("tagString",""),"reqStr":g.get("reqStr",0),
             "reqDex":g.get("reqDex",0),"reqInt":g.get("reqInt",0),
             "tier":g.get("Tier",99),"maxLevel":g.get("naturalMaxLevel",20),
             "grantedEffectId":g.get("grantedEffectId",""),
             "weapons":g.get("weaponRequirements",""),"gemFamily":g.get("gemFamily",""),
             "isSupport":is_sup}
        (supports if is_sup else skills).append(rec)
    result={"skills":skills,"support_gems":supports}
    os.makedirs(DATA_DIR,exist_ok=True)
    with open(os.path.join(DATA_DIR,"gems.json"),"w",encoding="utf-8") as f:
        json.dump(result,f,ensure_ascii=False,indent=2)
    print(f"  技能:{len(skills)} 辅助:{len(supports)}")

def update_uniques():
    print("更新暗金装备数据...")
    files=dir_list("src/Data/Uniques")
    all_items=[]
    for f in files:
        if f["type"]!="file" or not f["name"].endswith(".lua"): continue
        content=download(f["sha"])
        slot=f["name"].replace(".lua","")
        cleaned="\n".join(l for l in content.split("\n") if not l.strip().startswith("--"))
        import re
        entries=re.findall(r'\[\[\s*(.*?)\s*\]\]',cleaned,re.DOTALL)
        for entry in entries:
            lines=entry.strip().split("\n")
            if not lines: continue
            item={"name":lines[0].strip(),"baseType":lines[1].strip() if len(lines)>1 else "","slot":slot,"mods":[]}
            for line in lines[2:]:
                line=line.strip()
                if not line or line.startswith("Implicits:"): continue
                if line.startswith("Variant:"): item.setdefault("variants",[]).append(line.replace("Variant:","").strip())
                elif line.startswith("League:"): item["league"]=line.replace("League:","").strip()
                elif line.startswith("Requires Level"): item["level"]=line.replace("Requires Level","").strip()
                else: item["mods"].append(line)
            all_items.append(item)
        print(f"  {slot}: {len(entries)}件")
    with open(os.path.join(DATA_DIR,"uniques.json"),"w",encoding="utf-8") as f:
        json.dump(all_items,f,ensure_ascii=False,indent=2)
    print(f"  共{len(all_items)}件暗金")

def update_passives():
    print("更新天赋树数据...")
    sha=get_sha("src/TreeData/0_5/tree.lua")
    content=download(sha)
    tree=parse_lua(content)
    nodes=tree.get("nodes",{})
    def d2l(d):
        if isinstance(d,dict):
            if all(isinstance(k,int) for k in d.keys()):
                return [d2l(d[k]) for k in sorted(d.keys())]
            return {k:d2l(v) for k,v in d.items()}
        return d
    notables,keystones,asc_nodes=[],[],[]
    for nid,nd in nodes.items():
        if not isinstance(nd,dict): continue
        name=nd.get("name",""); stats=d2l(nd.get("stats",{}))
        if isinstance(stats,list): pass
        elif isinstance(stats,dict): stats=list(stats.values()) if all(isinstance(k,int) for k in stats.keys()) else [str(v) for v in stats.values()]
        else: stats=[]
        rec={"id":nid,"name":name,"stats":stats,"group":nd.get("group",0),"icon":nd.get("icon","")}
        if nd.get("ascendancyName",""): rec["ascendancy"]=nd["ascendancyName"]; asc_nodes.append(rec)
        elif nd.get("isKeystone"): keystones.append(rec)
        elif nd.get("isNotable") or nd.get("isMastery"): notables.append(rec)
    output={"notables":notables,"keystones":keystones,"ascendancy_nodes":asc_nodes}
    with open(os.path.join(DATA_DIR,"passive_nodes.json"),"w",encoding="utf-8") as f:
        json.dump(output,f,ensure_ascii=False,indent=2)
    print(f"  Notable:{len(notables)} Keystone:{len(keystones)} 升华:{len(asc_nodes)}")

def update_translations():
    print("更新技能中文译名...")
    import re
    texts={}
    for lang,code in [("cn","zh_cn"),("tw","zh_tw")]:
        try:
            r = httpx.get(f"https://poe2db.tw/{lang}/Skill_Gems", headers={"User-Agent":"Mozilla/5.0"}, timeout=15)
            table=r.text
            tbl_start=table.find("<table"); tbl_end=table.find("</table>",tbl_start)
            table=table[tbl_start:tbl_end+8] if tbl_start>0 and tbl_end>0 else table
            skills={}
            for m in re.finditer(r'href="/[^/]+/([^"]+)"[^>]*>\s*([^<]{2,15}?)\s*</a>',table):
                en=m.group(1).replace("_"," "); cn=m.group(2).strip()
                if cn and en and not cn.isascii() and en not in skills: skills[en]=cn
            texts[code]=skills
            print(f"  {lang}: {len(skills)}条")
        except Exception as e:
            print(f"  {lang}: 失败 - {e}")
            texts[code]={}
    with open(os.path.join(DATA_DIR,"skill_translations.json"),"w",encoding="utf-8") as f:
        json.dump(texts,f,ensure_ascii=False,indent=2)

if __name__=="__main__":
    print("=== PoE2 数据更新 ===\n")
    update_gems()
    update_uniques()
    update_passives()
    update_translations()
    print("\n✅ 全部更新完成")
