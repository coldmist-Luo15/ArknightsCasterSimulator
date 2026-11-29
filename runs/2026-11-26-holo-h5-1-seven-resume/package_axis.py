"""Export the verified actions of the retained 22-point replay."""
import json
from pathlib import Path
import subprocess
import sys
from zipfile import ZIP_DEFLATED, ZipFile

here=Path(__file__).resolve().parent
root=here.parents[1]
dest=Path(sys.argv[1]).resolve()
q=json.loads((dest/'request.json').read_bytes())
r=json.loads((dest/'result.json').read_bytes())
raw=json.loads((here/(sys.argv[2]+'-result.json')).read_bytes())
metrics=('stop','through_frame','score','squad_size','rune_ids','spawned','scheduled','kills','remaining_life','combat_unresolved','remaining')
assert all(r[k]==raw[k] for k in metrics)
assert r['squad_size']==len(q['squad'])==7 and not r['combat_unresolved']
assert set(r['rune_ids'])==set(q['recal_rune_ids']) and r['score']==sum(x['score'] for x in r['rune_selection'])==22
assert r['stop']=='stage_defeat' and r['remaining_life']==0 and 'end_frame' not in q
names={'sbell2':'圣聆初雪','whitw2':'荒芜拉普兰德','mostma':'莫斯提马','amgoat':'艾雅法拉','marcil':'玛露西尔','logos':'逻各斯','aphris':'谬因','antidr':'干扰装置','mantra':'真言'}
modules={'sbell2':'PLX-Y3','whitw2':'FUN-X3','mostma':'SPC-Y3','amgoat':'CCR-X3','marcil':'SPC-Y3','logos':'CCR-Δ3','aphris':'BLA-Y3','mantra':'PRI-X3'}
roster='、'.join(names[x['operator_id'].split('_')[-1]]+' '+modules[x['operator_id'].split('_')[-1]] for x in q['squad'])
places={}; steps=[]; witnesses=[]
for e in r['events']:
    if e['kind']!='player_input':
        witnesses.append(e)
        continue
    a=e['action']; uid=a['operator_id']; key=uid.split('_')[-1]; name=names[key]; k=a.get('kind','deploy')
    ws=[w for w in witnesses if w['frame']==e['frame'] and w.get('operator_id')==uid]
    assert not any(w['kind'].endswith('rejected') or w.get('outcome')=='owner_unavailable' for w in ws), (a,ws)
    ok={'deploy':('deploy',),'withdraw':('withdraw',),'skill':('skill_pressed','skill_button','chant_start'),'relay_deploy':('relay_deploy',)}
    assert any(w['kind'] in ok[k] for w in ws),(a,ws)
    if k in ('deploy','relay_deploy'):
        position={i:a[i] for i in ('row','col','direction')}
        if k=='deploy': places[uid]=position
    else:
        position=places[uid]
    if k=='skill': op=name+('开始吟唱爆破魔法' if key=='marcil' else '开启三技能')
    elif k=='relay_deploy': op='部署谬因的中继器 '+a['relay']
    else: op=('撤退' if k=='withdraw' else '部署')+name
    steps.append(dict(frame=e['frame'],operation=op,cost=f"{e['dp_before']} → {e['dp_after']}",cost_bar=e['cost_bar'],**position))
    witnesses=[]
assert [e['frame'] for e in sorted(q['actions'],key=lambda e:e['frame'])]==[s['frame'] for s in steps]
zero='／'.join(chr(64+x['choice']) for x in r['rune_selection'] if x['score']==0 and x['choices']>1)
income='自然回费为正常速度。' if not any(k.startswith('global_costrecovery_') for k in r['rune_ids']) else ''
rules=['## 所选词条','',f'三个零分分支依次为 {zero}。{income}','','| 分支 | 分值 | 游戏内效果 |','|---|---:|---|']
for rule in r['rune_selection']:
    ch=f"{rule['choice']}/{rule['choices']}" if rule['choices']>1 else '固定' if rule['id']=='base' else '单项'
    rules.append(f"| {ch} | {rule['score']} | {'。'.join(rule['description'].splitlines())} |")
leak,=[e for e in r['events'] if e['kind']=='enemy_escaped']
assert leak['frame']==r['through_frame'] and leak['enemy']=='enemy_1041_lazerd'
common=f"种子 {r['battle_random_seed']} 模拟战败。全局计划出现 {r['scheduled']} 敌，已出现 {r['spawned']}，击破 {r['kills']}。F{leak['frame']}，法术大师 A1（`{leak['target']}`）携 {leak['hp']:,.2f} 生命进入目标点，剩余耐久从 1 降至 0。"
notes=(here/(sys.argv[2]+'-notes.txt')).read_text(encoding='utf8').strip()
axis=dict(title=f"全息 H5-1 · 七人 22 级 · {r['kills']} 杀失败复盘",setup='国服 Android 2.7.91 / V079，30 逻辑帧/秒。七人均满配三技能，'+roster+'。',result=common+'\n\n'+notes+'\n\n'+'\n'.join(rules)+'\n\n## 操作',steps=steps)
ax=here/(sys.argv[2]+'-verified.json');ax.write_text(json.dumps(axis,ensure_ascii=False,indent=2),encoding='utf8')
export=Path.home()/'.codex/skills/arknights-timeline/scripts/export_timeline.py'
subprocess.run([sys.executable,'-X','utf8',str(export),str(ax),'--out',str(dest)],check=True)
nodes=json.loads((dest/'costbarruler.json').read_bytes());assert [u['frame'] for u in nodes]==list(dict.fromkeys(s['frame'] for s in steps))
files=['request.json','result.json','costbarruler.json','操作轴.md']
with ZipFile(dest.with_suffix('.zip'),'w',compression=ZIP_DEFLATED) as z:
    for n in files:z.write(dest/n,n)
with ZipFile(dest.with_suffix('.zip')) as z:
    assert z.testzip() is None and set(z.namelist())==set(files)
print(f"{r['kills']} kills, {len(steps)} accepted inputs, F{r['through_frame']}, {dest}")
