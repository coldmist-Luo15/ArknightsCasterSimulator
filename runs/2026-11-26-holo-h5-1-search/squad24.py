"""Check the legal 13-unit alternative against the task's V079 table and price its first two cards."""
from collections import defaultdict
import json

from opening_search import OUT, STAGE, save
from arkengine.caster_catalog import resolve_caster_loadout
from arkengine.natural_cost import NaturalCostClock
from arkengine.opening_scene import PinnedTables
from arkengine.skill_recovery import deploy_skill


def main():
    t=PinnedTables()
    stage=t.read('excel/crisis_v2_table.json')['recalRuneData']['seasons']['recalRune_season_1']['stages'][STAGE]
    level=t.read('levels/'+stage['levelId'].lower()+'.json')
    runes=stage['runes']
    groups=defaultdict(list)
    for r in runes.values():
        groups[r['exclusiveGroupId']].append(r['score'])
    no_dp_max=sum(max(scores) for group,scores in groups.items() if group!='global_cost_recover')
    baseline=json.loads((OUT/'request-24.json').read_bytes())
    # Each change here swaps choices in the same group and keeps the score.
    replacements={'global_squadnum_2':'global_pcharnum_3','tyokai_fightback_3':'tyokai_immue_3'}
    selected=[replacements.get(k,k) for k in baseline['recal_rune_ids']]
    active_groups=[runes[k]['exclusiveGroupId'] for k in selected if runes[k]['exclusiveGroupId']]
    score=sum(runes[k]['score'] for k in selected)
    assert len(active_groups)==len(set(active_groups)) and no_dp_max==22 and score==24
    slots=level['options']['characterLimit']+int(runes['global_pcharnum_3']['packedRune']['runes'][0]['blackboard'][0]['value'])
    bench=[('艾雅法拉',3,'X'),('谬因',3,'Y'),('圣聆初雪',3,'Y'),('逻各斯',3,'D'),('莫斯提马',3,'Y'),
           ('荒芜拉普兰德',3,'X'),('澄闪',3,'Y'),('玛露西尔',3,'Y'),('妮芙',3,'X'),
           ('雪绒',2,'Y'),('林',3,'Y'),('伊芙利特',2,'D'),('烛煌',3,'X')]
    cards=[resolve_caster_loadout(t,*pick) for pick in bench]
    assert len({c['operator_id'] for c in cards})==len(bench)==13 and slots==5
    dt=t.fixed_timestep()
    interval=runes['global_costrecovery_2']['packedRune']['runes'][0]['blackboard'][0]['value']*level['options']['costIncreaseTime']
    clock=NaturalCostClock(interval,dt)
    initial=level['options']['initialCost']
    paid=0
    earliest=[]
    for name,fee in [('艾雅法拉',cards[0]['panel_attributes']['cost']),('谬因',cards[1]['panel_attributes']['cost']),('中继器',3)]:
        paid+=int(fee)
        earliest.append([name,clock.credit_frame(paid-initial)])
    first=earliest[0][1]
    windows={}
    for bonus in range(10,20):
        gauge,_=deploy_skill(t,cards[0],first)
        gauge.state.points+=bonus
        f=first
        while gauge.state.points<gauge.state.cost:
            f+=1
            gauge.state.advance(gauge.step)
        windows[bonus]=f
    save('squad24.json',dict(stage=STAGE,score=score,score_ceiling_without_dp_penalty=no_dp_max,
        score_ceiling_all_groups=sum(map(max,groups.values())),selected_rune_ids=selected,
        squad_limit=13,simultaneous_deployment_limit=slots,
        squad=[dict(operator=c['name'],skill=c['skill'],module=c['module'],fee=c['panel_attributes']['cost']) for c in cards],
        earliest_without_other_spending=earliest,eyja_sp_bonus_to_ready_frame=windows,
        status='candidate selection and resource timing only',sponsor_hp=10000*(1+3+2+3.5)))

if __name__=='__main__':
    main()
