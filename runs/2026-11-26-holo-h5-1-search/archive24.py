import json
from pathlib import Path
from shutil import copyfile
from zipfile import ZipFile, ZIP_DEFLATED
import sys
from trial import OUT
from arkengine.opening_scene import PinnedTables
from arkengine.recal_scene import describe_selection

sys.path.insert(0,str(Path.home()/".codex/skills/arknights-timeline/scripts"))
from export_timeline import render

dest=OUT.parent/"2026-11-26-holo-h5-1-24-21"
src=OUT/"tactical24"
names={"1046_sbell2":"圣聆初雪","1038_whitw2":"荒芜拉普兰德","180_amgoat":"艾雅法拉",
       "213_mostma":"莫斯提马","4141_marcil":"玛露西尔","4133_logos":"逻各斯","4229_aphris":"谬因"}
setup="国服 V079，30 帧/秒，种子 0。编队 8 人，上场 6 人。圣聆初雪 S3 Y3、荒芜拉普兰德 S3 X3、艾雅法拉 S3 X3、莫斯提马 S3 Y3、玛露西尔 S3 Y3、逻各斯 S3 Δ3。谬因 S3 Y3 与澄闪 S3 Y3 在编队中。自然回费减半，同时部署上限 5；所选全部词条见 request.json。"
tables=PinnedTables()
versions=[("wolf24_logos_blast",dest,"F6480 圣聆初雪倒下，F6705 的开技输入未执行。"),
          ("wolf_snow_again",dest/"F7444变体","F6239 圣聆初雪处于无法开技状态，F7180 只有 21 费，谬因需 24 费，随后 F7400 开技也未执行。")]
for variant,path,miss in versions:
    path.mkdir(parents=True,exist_ok=True)
    for k in ("request","result"):
        copyfile(src/(variant+"-"+k+".json"),path/(k+".json"))
    r=json.loads((path/"result.json").read_bytes())
    assert r["kills"]==21 and r["score"]==24 and r["stop"]=="stage_defeat" and r["battle_random_seed"]==0
    steps=[]
    places={}
    for i,e in enumerate(r["events"]):
        if e["kind"]!="player_input":
            continue
        a=e["action"]
        uid=a["operator_id"]
        kind=a.get("kind","deploy")
        witnesses=[q for q in r["events"][:i] if q["frame"]==e["frame"] and q.get("operator_id")==uid]
        if any(q["kind"].endswith("rejected") or q.get("outcome")=="owner_unavailable" for q in witnesses):
            continue
        assert witnesses and any(q["kind"] in ("deploy","withdraw","skill_button","skill_pressed","chant_start") for q in witnesses)
        name=names[uid[5:]]
        if kind=="deploy":
            places[uid]={k:a[k] for k in ("row","col","direction")}
            operation="部署"+name
        elif kind=="withdraw":
            operation="撤退"+name
        else:
            operation=name+("开始吟唱爆破魔法" if name=="玛露西尔" else "开启三技能")
        steps.append(dict(frame=e["frame"],operation=operation,cost=f"{e['dp_before']} → {e['dp_after']}",
            cost_bar=e["cost_bar"],**places[uid]))
    leak,=(e for e in r["events"] if e["kind"]=="enemy_escaped")
    result=f"模拟战败。F{leak['frame']} 第九碎片（编号 9）的第一架法术大师 A1 漏入蓝门，剩余生命从 1 降至 0。该机余 {leak['hp']:,.2f} 生命。全局计划 64 敌，已出 {r['spawned']}，击破 21。{miss}下表列出 {len(steps)} 个已执行操作。"
    result=result.replace("第九碎片（编号 9）","第 10 个出怪片段（编号 9）")
    q=json.loads((path/"request.json").read_bytes())
    stage=tables.read("excel/crisis_v2_table.json")["recalRuneData"]["seasons"]["recalRune_season_1"]["stages"][q["stage_id"]]
    assert set(q["recal_rune_ids"])==set(r["rune_ids"])
    runes=describe_selection(stage,q["recal_rune_ids"])
    assert sum(rule["score"] for rule in runes)==24
    table=["## 本局词条（24 级）","","分支序号按该版本关卡表的显示顺序排列。","","| 分支 | 分值 | 所选效果 |","|---|---:|---|"]
    for rule in runes:
        choice=f"{rule['choice']}/{rule['choices']}" if rule['choices']>1 else "固定" if rule["id"]=="base" else "单项"
        effect="。".join(rule["description"].splitlines())
        table.append(f"| {choice} | {rule['score']} | {effect} |")
    axis=dict(title=f"全息 H5-1 · 24 级 21 杀 · F{leak['frame']} 失败复盘",setup=setup,
              result=result+"\n\n"+"\n".join(table)+"\n\n## 操作",steps=steps)
    ruler,md=render(axis)
    (path/"costbarruler.json").write_text(ruler,encoding="utf8")
    (path/"操作轴.md").write_text(md,encoding="utf8")
    assert [n["frame"] for n in json.loads(ruler)]==[s["frame"] for s in steps]
with ZipFile(dest.with_suffix(".zip"),"w",compression=ZIP_DEFLATED) as z:
    for path in sorted(dest.rglob("*")):
        if path.is_file():
            z.write(path,path.relative_to(dest))
with ZipFile(dest.with_suffix(".zip")) as z:
    assert z.testzip() is None and len(z.namelist())==8
print(dest)
