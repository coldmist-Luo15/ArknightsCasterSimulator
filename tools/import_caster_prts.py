"""Compile PRTS descriptions and technical remarks from the verified local page revisions."""
from html import unescape
from html.parser import HTMLParser
import hashlib
import json
from pathlib import Path
import re
import sys
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'tools'))
from arkengine.opening_scene import PinnedTables
from arkengine.caster_catalog import GALLUS, target_casters
from arkengine.caster_prts import PAGE_REVISIONS
from prts_skill_rows import SkillTables, rank_evidence, read_page

OUTPUT = ROOT / "mechanics/caster-prts.json"
SOURCE = ROOT / "runs/2026-11-18-phase1d/prts"
EXTRA_PAGES = {"char_180_amgoat": "eyja", "char_4133_logos": "logos"}


def sections(html, level):
    parts = re.split(rf'<h{level} id="([^"]+)">', html)
    return dict(zip(parts[1::2], parts[2::2]))


def ordinary_tables(html):
    # These tables have a single responsive rendering. Reuse the desktop table reader.
    parser = SkillTables()
    parser.feed(html.replace('class="wikitable logo"', 'class="wikitable nomobile logo"'))
    parser.close()
    return parser.tables


def remarks(table):
    headings = [i for i, row in enumerate(table) if row == ["备注"]]
    if not headings:
        return []
    index, = headings
    return [note.strip() for row in table[index + 1:] for cell in row
            for note in cell.split("※") if note.strip()]


class ModuleRows(HTMLParser):
    """Pair each visible level description with the level icon in its own row."""
    def __init__(self):
        super().__init__()
        self.depth = 0
        self.row = self.desc = self.current_level = None
        self.hidden = []
        self.words = []
        self.levels = {}

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "div":
            self.depth += 1
        classes = attrs.get("class", "").split()
        if "equip-level-row" in classes:
            self.row, self.current_level = self.depth, None
        if self.row is None:
            return
        if tag == "img" and self.current_level is None:
            match = re.search(r"模组等级_(\d+)\.png", unquote(attrs["src"]))
            if match:
                self.current_level = int(match[1])
        if "equip-level-desc" in classes:
            self.desc, self.words = self.depth, []
        if self.desc is not None:
            if tag == "br" and not self.hidden:
                self.words.append(" ")
            if tag == "span" and (self.hidden or "display:none" in attrs.get("style", "").replace(" ", "")):
                self.hidden.append(tag)

    def handle_endtag(self, tag):
        if tag == "span" and self.hidden:
            self.hidden.pop()
        if tag == "div":
            if self.desc == self.depth:
                description = " ".join("".join(self.words).split())
                if not self.current_level or not description or self.current_level in self.levels:
                    raise ValueError("PRTS 模组等级或效果无法唯一识别")
                self.levels[self.current_level] = description
                self.desc = None
            if self.row == self.depth:
                self.row = None
            self.depth -= 1

    def handle_data(self, data):
        if self.desc is not None and not self.hidden:
            self.words.append(data)


def page_record(uid, unit, tables):
    folder = (SOURCE.parent.parent / "2026-11-18-phase1c" / ("prts-" + EXTRA_PAGES[uid])
              if uid in EXTRA_PAGES else SOURCE / uid)
    if uid == GALLUS:
        folder = ROOT / "runs/2026-11-26-gallus/prts" / uid
    skill_tables, source = read_page(folder, unit["name"])
    raw = (folder / 'response.json').read_bytes()
    if hashlib.sha256(raw).hexdigest() != source["sha256"]:
        raise ValueError("PRTS 页面在读取期间改变")
    by_section = sections(json.loads(raw)["parse"]["text"], 2)
    source["snapshot"] = (folder / 'response.json').relative_to(ROOT).as_posix()
    source["permalink"] = f"https://prts.wiki/index.php?oldid={source['revision']}"
    source["retrieved_at"] = json.loads((folder / 'manifest.json').read_bytes())['sources'][0]['retrieved_at']

    branch, = ordinary_tables(by_section["特性"])
    if branch[0] not in (["分支", "描述"], ["分支", "条件", "描述"]) or ["分支信息"] not in branch:
        raise ValueError(f"未知分支表 {uid}")
    talent_notes = {}
    for table in ordinary_tables(by_section["天赋"]):
        if len(table) == 2 and table[-1] == [""]:
            continue  # Illustration-only talent range table.
        if "天赋" not in table[0][0]:
            raise ValueError(f"未知天赋表 {uid}")
        talent_notes[table[0][0]] = [n for n in remarks(table) if not n.startswith(("<ISW-α>", "<RA-α>"))]
    sub = re.split(r'<p><b>技能(\d+)（', by_section["技能"])
    per_slot = dict(zip(sub[1::2], sub[2::2]))
    skill_rows = {}
    for slot, binding in enumerate(unit["skills"], 1):
        sid = binding["skillId"]
        last = tables.read("excel/skill_table.json")[sid]["levels"][-1]
        row = rank_evidence(skill_tables, last["name"], "Rank Ⅲ", last["spData"])
        if row["status"] != "matched":
            raise ValueError(f"PRTS 与技能表专三行不能对应 {uid}/{sid}: {row['status']}")
        table, = [t for t in skill_tables if t and last["name"] in t[0] and any(r and r[0] == "Rank Ⅲ" for r in t)]
        footnotes = [unescape(re.sub(r"<[^>]+>", "", note)).strip()
                     for note in re.findall(r'<span class="reference-text">(.*?)</span>\s*</li>',
                                            per_slot[str(slot)], re.S)]
        skill_rows[slot] = dict(id=sid, name=last["name"], description_m3=row["description"],
                                notes=remarks(table), footnotes=footnotes)

    pages = sections(by_section.get("模组", ""), 3)
    modules = {}
    equips = tables.read("excel/uniequip_table.json")
    for mid in equips["charEquip"].get(uid, ()):
        cfg = equips["equipDict"][mid]
        if cfg["type"] == "INITIAL" or cfg["isSpecialEquip"]:
            continue
        parser = ModuleRows()
        parser.feed(pages[cfg["uniEquipName"]])
        parser.close()
        levels = {p["equipLevel"] for p in tables.read("excel/battle_equip_table.json")[mid]["phases"]}
        if set(parser.levels) != levels:
            raise ValueError(f"PRTS 模组等级不匹配 {mid}: {parser.levels}")
        modules[mid] = dict(name=cfg["uniEquipName"], levels=parser.levels)
    return dict(name=unit["name"], source=source, branch=branch[1][0], trait=branch[branch.index(["分支信息"]) - 1][-1],
                branch_notes=branch[branch.index(["分支信息"]) + 1], talent_notes=talent_notes,
                skills=skill_rows, modules=modules)


def build():
    tables = PinnedTables()
    operators = {uid: page_record(uid, unit, tables) for uid, unit in target_casters(tables).items()
                 if uid in PAGE_REVISIONS}
    if {uid: row["source"]["revision"] for uid, row in operators.items()} != PAGE_REVISIONS:
        raise ValueError("本地术师页面与已固定的修订版本不符")
    return dict(commit=tables.source["commit"], operators=operators)


if __name__ == "__main__":
    document = build()
    OUTPUT.write_text(json.dumps(document, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\r\n")
    print(len(document["operators"]), "名干员的 PRTS 技能与模组备注已导入")
