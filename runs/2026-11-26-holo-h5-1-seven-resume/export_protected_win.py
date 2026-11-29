"""Ship the actual protected H5-1 win as a local operator and cost-bar timeline."""
import json
from pathlib import Path
import subprocess
import sys

from observed_timeline import here,run_caster_stage,tables,valid_win


SOURCE='protected-logos-response-normal-snow-inbound-covered-1407735752-1982040983.json'
NAMES={'sbell2':'圣聆初雪','whitw2':'荒芜拉普兰德','mostma':'莫斯提马','amgoat':'艾雅法拉',
       'marcil':'玛露西尔','logos':'逻各斯','antidr':'干扰装置','mantra':'真言'}
MODULES={'sbell2':'Y','whitw2':'X','mostma':'Y','amgoat':'X','marcil':'Y','logos':'Δ','mantra':'X'}


def write(path,value):
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf8')


def run():
    saved=json.loads((here/SOURCE).read_bytes())
    q=saved['request']
    d=run_caster_stage(tables,q)
    assert valid_win(d) and json.loads(json.dumps(d))==saved['result']
    inputs=[e for e in d['events'] if e['kind']=='player_input']
    assert [e['action'] for e in inputs]==q['actions']
    assert not any(e['kind'].endswith('_rejected') for e in d['events'])
    steps=[]
    for e in inputs:
        a=e['action']
        short=a['operator_id'].split('_')[-1]
        name=NAMES[short]
        action=a.get('kind','deploy')
        row=dict(frame=e['frame'],cost=f"{e['dp_before']} → {e['dp_after']}",cost_bar=e['cost_bar'])
        if action=='deploy':
            row.update(operation='部署'+name,**{k:a[k] for k in ('row','col','direction')})
        elif action=='withdraw':
            row['operation']=f"撤退{name}（返 {e['dp_after']-e['dp_before']} 费）"
        elif action=='skill':
            row['operation']=f'按{name}'+('二技能' if short=='logos' else '三技能')
        else:
            raise ValueError(action)
        steps.append(row)
    roster='、'.join(f"{NAMES[u]} {'S2' if u=='logos' else 'S3'}/{MODULES[u]}3" for u in NAMES if u!='antidr')
    summary=(f"从 F0 模拟通关。F10720 击破最后一名组长，F{d['through_frame']} 结算。64 敌全灭，剩 1 生命。"
             f"战斗种子 `{q['battle_random_seed']}`，地图种子 `{q['map_random_seed']}`。\n\n"
             "艾雅法拉 F2899 落 D9 朝左，F2941 炮机锁定 D9，F2953 撤退。F9576 先撤 E9 的莫斯提马，费用从 67 返到 79，再在同格朝上部署逻各斯，费用降到 51。"
             "这份表对应这对种子的完整模拟回放。\n\n[词条选择](词条选择.md) · [费用尺](costbarruler.json) · [输入](request.json) · [回放](result.json)")
    axis=dict(title='全息 H5-1 七术师 22 级通关轴',setup='国服 V079，七人精二满级、满潜、专三、三级模组。'+roster+'。',result=summary,steps=steps)
    dest=here/'deploy-protection-clear-1407735752'
    dest.mkdir(exist_ok=True)
    write(dest/'request.json',q)
    write(dest/'result.json',d)
    write(dest/'verified-axis.json',axis)
    rules=['# 全息 H5-1 词条选择','','七术师 22 级。自然回费保持正常速度。','','| 选项 ID | 分值 | 游戏内效果 |','|---|---:|---|']
    for entry in d['rune_selection']:
        description='。'.join(entry['description'].splitlines()).replace('|','\\|')
        rules.append(f"| `{entry['id']}` | {entry['score']} | {description} |")
    (dest/'词条选择.md').write_text('\n'.join(rules)+'\n',encoding='utf8')
    exporter=Path('C:/Users/Administrator/.codex/skills/arknights-timeline/scripts/export_timeline.py')
    subprocess.run([sys.executable,str(exporter),str(dest/'verified-axis.json'),'--out',str(dest)],check=True)
    ruler=json.loads((dest/'costbarruler.json').read_bytes())
    assert [entry['frame'] for entry in ruler]==list(dict.fromkeys(row['frame'] for row in steps))
    print(d['kills'],d['squad_size'],d['score'],d['through_frame'],d['remaining_life'],len(steps),len(ruler),dest,flush=True)


if __name__=='__main__':
    from pinned_inputs import warm
    warm()
    run()
