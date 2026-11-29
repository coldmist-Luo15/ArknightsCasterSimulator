"""Export the winning inputs and paired seed evidence without the other working-tree changes."""
import csv
import gzip
import json
import runpy
from pathlib import Path
from study import *
from pinned_inputs import warm

name='nov27-bait-clear-tail'
war,nav=1727549616,1664913877
root=here.parents[1]/'guides'/'H5-1-22'/'01-bait'
export=runpy.run_path(str(Path.home()/'.codex/skills/arknights-timeline/scripts/export_timeline.py'))['render']
labels={S:'圣聆初雪',W:'荒芜拉普兰德',M:'莫斯提马',E:'艾雅法拉',B:'玛露西尔',L:'逻各斯',T:'真言',J:'干扰装置'}
q=load(name);q.update(battle_random_seed=war,map_random_seed=nav)
d=json.loads((here/f'clear-{name}-{war}-{nav}.json').read_bytes())
assert d['stop']=='stage_victory_projected' and d['remaining_life']==1 and d['kills']==d['spawned']==d['scheduled']==64 and not d['combat_unresolved']
assert q['recal_rune_ids']==list(d['rune_ids']) and sum(x['score'] for x in d['rune_selection'])==22
es=d['events'];pressed=[e for e in es if e['kind']=='player_input'];assert [e['action'] for e in pressed]==q['actions']
chants={e['frame']:e['cast_frame'] for e in es if e['kind']=='chant_start'}
ends={t for f,t in chants.items() if t-f<450}
cards={a['operator_id']:a['skill'] for a in q['squad']}
steps=[];places={};extra=[]
for e in pressed:
    a=e['action'];f,u=a['frame'],a['operator_id'];kind=a.get('kind','deploy')
    step=dict(frame=f,cost_bar=e['cost_bar'],cost=f"{e['dp_before']} → {e['dp_after']}")
    if kind=='deploy':
        assert any(x['kind']=='deploy' and x.get('operator_id')==u and x['frame']==f for x in es)
        step.update(operation='部署'+labels[u],row=a['row'],col=a['col'],direction=a['direction'])
        places[u]=chr(65+a['row'])+str(a['col']+1)
    elif kind=='withdraw':
        assert any(x['kind']=='withdraw' and x.get('operator_id')==u and x['frame']==f for x in es)
        step['operation']='撤退'+labels[u]+'（'+places.pop(u)+'）'
    else:
        if u==B:
            if f in chants:
                desc='开始吟唱，' + ('在下表指定帧再次按键' if chants[f] in ends else '吟唱至自动释放')
            elif f in ends:desc='再次按键，结束本次吟唱'
            else:extra.append(f);continue
        else:
            assert any(x['frame']==f and x.get('operator_id')==u and x['kind'] in ('skill_button','skill_pressed') for x in es)
            desc=f'开启{cards[u]}技能'
        step['operation']=f'{labels[u]}（{places[u]}）{desc}'
    steps.append(step)
assert extra==[2485,2576,2856,8698]
warm()
confirmed=run_caster_stage(tables,q)
assert json.loads(json.dumps(confirmed))==d
clean=dict(q,actions=[a for a in q['actions'] if a['frame'] not in extra])
manual=run_caster_stage(tables,clean)
assert [e for e in confirmed['events'] if not(e['kind']=='player_input' and e['frame'] in extra)]==manual['events']
assert all(confirmed[k]==manual[k] for k in confirmed if k!='events')
root.mkdir(parents=True,exist_ok=True)
setup='国服 V079，全息作战 H5-1，七术师 22 级。干员精二满级、满潜、所用技能专三、模组三级。阵容、词条和复跑统计见[攻略说明](README.md)。'
axis=dict(title='全息 H5-1 七术师 22 级 · 引炮轴',setup=setup,
          result='代表局的战斗种子为 1727549616，地图种子为 1664913877。F11287 胜利，64 敌全灭，剩余 1 生命。各行列出该局成功操作的输入帧及当时费用。操作窗口未逐项验证。',steps=steps)
ruler,table=export(axis)
(root/'costbarruler.json').write_text(ruler,encoding='utf8')
(root/'操作轴.md').write_text(table+'\n玛露西尔的三次手动停吟在 F2365、F7461 和 F8271。原始请求还在 F2485、F2576、F2856、F8698 按过技能键。在本代表局中删去这四次按键，逐帧战斗事件和结算一致。全部抽样使用保留原始按键的请求。\n',encoding='utf8')
(root/'request.json').write_text(json.dumps(q,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
(root/'replay.json.gz').write_bytes(gzip.compress(json.dumps(d,ensure_ascii=False,separators=(',',':')).encode(),mtime=0))
batches=[('固定验收',2026112622,100,1),('独立批次一',271330,96,1),('独立批次二',271333,80,0),('独立批次三',271354,120,3)]
rows=[];cross=set();winrows=[]
for label,tag,count,wins in batches:
    batch=[v for l in (here/f'pairs-{tag}.jsonl').read_bytes().splitlines() if (v:=json.loads(l))['route']==name]
    assert len(batch)==count
    accepted=[]
    for a in sorted(batch,key=lambda v:(v['battle'],v['map'])):
        key=a['battle'],a['map'];assert key not in cross;cross.add(key)
        win=a['stop']=='stage_victory_projected' and a['k']==a['spawned']==a['total']==64 and a['life']==1 and not a['unresolved']
        assert win or (a['stop']=='stage_defeat' and a['life']==0 and not a['unresolved'])
        rows.append((label,tag,*key,a['f'],a['k'],a['spawned'],a['total'],a['life'],a['stop']))
        if win:accepted.append(a);winrows.append((label,*key,a['f']))
    assert len(accepted)==wins
with (root/'seed-results.csv').open('w',encoding='utf-8-sig',newline='') as out:
    writer=csv.writer(out);writer.writerow(('批次','抽样种子','战斗种子','地图种子','结算帧','击破','已生成','关卡总数','剩余生命','结算'));writer.writerows(rows)
text0=['# 全息 H5-1 七术师 22 级 · 引炮轴','','同一条固定操作轴在最新独立抽取的 120 对战斗与地图种子中通关 **3 局（2.5%）**。事先指定的固定百组通关 **1 局（1%）**。四批共 396 对不同种子，合计 5 胜（约 1.26%）。这些数字记录模拟抽样结果，实机成功率尚待验证。','',
       '[人工操作轴](操作轴.md) · [费用尺节点](costbarruler.json) · [代表局请求](request.json) · [完整回放（gzip JSON）](replay.json.gz) · [逐种子复跑结果](seed-results.csv)','','## 阵容与打法','',
       '| 干员 | 技能 | 模组 |','|---|---:|---|']
for c in q['squad']:text0.append(f"| {labels[c['operator_id']]} | {c['skill']} | {'Δ' if c['module']=='D' else c['module']} |")
text0.extend(['','精二满级、满潜、上述技能专三、模组三级。F2899 在 D9 朝左放艾雅法拉引炮，F2953 主动撤退。击破豪华赞助无人机后，F5415 将干扰装置放在 E5。F5754 撤回逻各斯，让出 F7 给再次部署的玛露西尔。末波 F9031 开荒芜拉普兰德三技能，F9550 开真言三技能，F9576 先撤 E9 的莫斯提马，再在 E9 朝上部署逻各斯；F9876 开逻各斯二技能。'.replace('；','，'),
              '','技能时机按固定轴执行。若某局技力未满，按键可能落空。费用尺可用 Python 版 CostBarRuler 打轴器的“打开”加载。','',
              '## 词条选择','', '| 组 | 选项 ID | 所选效果 | 分值 |','|---|---|---|---:|'])
for row in d['rune_selection']:
    txt='<br>'.join(row['description'].splitlines()).replace('|','\\|')
    text0.append(f"| {row['group']} | `{row['id']}` | {txt} | {row['score']} |")
text0+=['| **合计** | | | **22** |','','## 复跑记录','','| 批次 | 抽样种子 | 胜 / 总局数 |','|---|---:|---:|']
for label,tag,count,wins in batches:text0.append(f'| {label} | {tag} | {wins}/{count} |')
text0+=['','每次从 F0 开始，战斗与地图各使用一个种子。通关要求 64 敌均已生成并击破、剩余 1 生命、正式回放返回胜利且无未结算项。逐种子表保留每一局的终帧与击破数。','','| 通关批次 | 战斗种子 | 地图种子 | 胜利帧 |','|---|---:|---:|---:|']
text0+=[f'| {label} | {a} | {b} | F{f} |' for label,a,b,f in winrows]
text0+=['','回放使用本地 V079 七术师全息逐帧入口。压缩回放可直接解包核对，包含完整玩家输入、炮击、击破与结算事件。此版攻略的提交只包含攻略和复盘资料。']
(root/'README.md').write_text('\n'.join(text0)+'\n',encoding='utf8')
assert [a['frame'] for a in json.loads(ruler)]==list(dict.fromkeys(s['frame'] for s in steps))
print('verified',len(steps),'actions',len(rows),'seed pairs',len(winrows),'wins',root)
