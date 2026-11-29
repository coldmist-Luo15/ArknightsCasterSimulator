"""One 24-risk Aphris S3 firing position against the three starting Frost drones."""
from collections import defaultdict
from itertools import groupby
from math import hypot
from pathlib import Path

from opening_search import (STAGE, RUNES, PinnedTables, OpeningScene, StageRouteCursor,
                            compile_route, movement_cap, scaled_move_attribute, _raw_f32,
                            groups_and_schedule, NaturalCostClock, save)
from damage import blackboard, card_and_evidence, enemies
from arkengine.aphris_magazine import run_aphris_magazine
from arkengine.aphris_relays import AphrisRelays
from arkengine.caster_ranges import skill_range_cells
from arkengine.eyja_aura import FlameBreath
from arkengine.caster_catalog import resolve_caster_loadout
from arkengine.caster_prefabs import _prefab
from arkengine.fixed import ONE
from arkengine.skill_recovery import deploy_skill


def periods(frames):
    return [[part[0][1],part[-1][1]] for _,g in groupby(enumerate(frames),lambda x:x[1]-x[0])
            if (part:=list(g))]


def crossings(t,scene,unit,birth,start,end,cells,scale):
    rid=birth['route_index']
    route=compile_route(scene,rid,unit)
    assert not any(route['spawn_offset'].values()) and not any(route['spawn_random_range'].values())
    assert not any(c.get('randomize_reach_offset') for c in route['commands'])
    assert t.enemy_birth(unit)['_delayToBorn']==0
    dt=t.fixed_timestep()
    pos=tuple(route['start'][a] for a in ('row','col'))
    cur=StageRouteCursor(route,route['commands'][0]['source'],pos,(0,0),t.enemy_steering(unit),dt,{},[],None)
    cap=movement_cap(scaled_move_attribute(route['base_move_speed'],_raw_f32(scale)),route['level_move_multiplier'])
    seen=[]
    for f in range(birth['frame'],end+1):
        if f>=birth['frame']+2:
            _,escaped=cur.step(f,birth['instance_id'],cap)
            if escaped:
                break
        if f>=start and tuple(round(q) for q in cur.position) in cells:
            seen.append(f)
    return periods(seen)


def main():
    t=PinnedTables()
    s=t.read('excel/crisis_v2_table.json')['recalRuneData']['seasons']['recalRune_season_1']['stages'][STAGE]
    l=t.read('levels/'+s['levelId'].lower()+'.json')
    db={r['Key']:r['Value'][0]['enemyData'] for r in t.read('levels/enemydata/enemy_database.json')['enemies']}
    scene=OpeningScene(s,l,db,[],{},{},t.source)
    # These swaps introduce zero hidden-group effects; the existing scheduler helper's sequence is identical.
    change={'global_squadnum_2':'global_pcharnum_3','tyokai_fightback_3':'tyokai_immue_3'}
    runes=[change.get(k,k) for k in RUNES]+['global_costrecovery_2']
    for k in list(change)+list(change.values())+['global_costrecovery_2']:
        assert not any('hidden_group' in e['key'] for e in s['runes'][k]['packedRune']['runes'])
    assert sum(s['runes'][k]['score'] for k in runes)==24
    groups,births=groups_and_schedule(s,scene,t)
    ef=[e for k in runes for e in s['runes'][k]['packedRune']['runes']]
    units=enemies(scene,ef,births)
    card,ev=card_and_evidence(t,3)
    relay=AphrisRelays(t,card,ev)
    dp=NaturalCostClock(2,t.fixed_timestep())
    place=dict(row=4,col=4,direction='DOWN')
    assert scene.tile(4,4)['buildableType']=='RANGED'
    actions=[]
    # 19 DP paid to Eyja, no spend or refunds from anyone else in this budget.
    purchase=dp.credit_frame(19+24-10)
    allpaid=dp.credit_frame(19+24+3*relay.cost-10)
    gauge,_=deploy_skill(t,card,purchase)
    tready=purchase
    while gauge.state.points<gauge.state.cost:
        tready+=1
        gauge.state.advance(gauge.step)
    press=max(allpaid,tready)+9
    relay.switch(press+1,True)
    funds=3*relay.cost
    for offset,rr,cc,dr in ((10,2,4,'RIGHT'),(25,2,6,'UP'),(40,5,6,'LEFT')):
        inp=dict(relay='转向'+str(len(actions)+1),row=rr,col=cc,direction=dr)
        funds=relay.deploy(press+offset,inp,scene,place,funds)
        assert relay.events[-1]['kind']=='relay_deploy'
        actions.append(dict(frame=press+offset,**inp))
    assert funds==0
    opts=dict(rows=8,cols=12,placement=place,relays=actions)
    geo=skill_range_cells(t,card,opts)
    cells=set(geo['cells'])
    factor=1+next(blackboard(e)['atk'] for e in ef if e['key']=='char_attribute_additive_mul')
    aura=FlameBreath.from_card(t,resolve_caster_loadout(t,'艾雅法拉',3,'X'))
    atk_bonus=aura.bonus('CASTER',owner_on_field=False)/ONE
    ev=dict(ev,skill_blackboard=[dict(b,value=b['value']+atk_bonus) if b['key']=='atk' else b for b in ev['skill_blackboard']])
    frost='enemy_1042_frostd'
    raw_frost=_prefab(t,'enemies',frost)
    fb=next(row['fields']['_buffs'][0] for row in raw_frost['components'] if row['script']=='AuraAbility' and row['path']=='Talents/atkSpeedDown')
    slow=next(b['value'] for b in db[frost]['talentBlackboard'] if b['key']=='atkSpeedDown.attack_speed')
    assert fb['maxStackCnt']==1 and fb['independentCharacterSource']==0
    eff_card=dict(card,panel_attributes=dict(card['panel_attributes'],atk=card['panel_attributes']['atk']*factor,
                                             attackSpeed=card['panel_attributes']['attackSpeed']*(1+slow)))
    charge=next(bb['value'] for bb in ev['skill_blackboard'] if bb['key']=='charge_time')
    first_attack=press+round(charge/t.fixed_timestep())+2
    hits={}
    for rid in (1,2,3):
        pos=l['routes'][rid]['startPosition']
        distance=hypot(pos['col']-place['col'],pos['row']-place['row'])
        assert l['routes'][rid]['checkpoints'][0]['time']==270
        if (pos['row'],pos['col']) not in cells:
            hits[rid]=dict(tile=pos,aura_distance=distance,on_beam=False)
            continue
        assert distance < 2.5
        calc=run_aphris_magazine(t,eff_card,ev,dict(**opts,frame=first_attack,
            target=dict(**pos,resistance=units[frost]['res'],hp=units[frost]['hp'])))
        last=calc['hits'][-1]
        hits[rid]=dict(tile=pos,aura_distance=distance,on_beam=True,first_hit=calc['hits'][0]['impact_frame'],
                       last_hit=last['impact_frame'],shots=len(calc['hits']),remaining_hp=last['hp_after_q32']/ONE,
                       attack_period=calc['attack_period'],damage_per_full_round=calc['hits'][0]['damage_q32']/ONE)
    last_frame=max(h['last_hit'] for h in hits.values() if h['on_beam'])
    # Crossing frames for the same beam without participants retiming the original flight paths.
    windows=[]
    for b in births:
        unit=b['enemy_key']
        if unit in ('enemy_1105_tyokai_2','enemy_1017_defdrn','enemy_1041_lazerd') and (b['frame']<=last_frame or b['route_index'] in (41,42,47,50,51,52)):
            scale=.6*(4 if unit=='enemy_1105_tyokai_2' else 1)
            spans=crossings(t,scene,unit,b,first_attack if b['frame']<=last_frame else b['frame'],
                last_frame if b['frame']<=last_frame else 12000,cells,scale)
            windows.append(dict(enemy=unit,route=b['route_index'],birth_frame=b['frame'],on_line_unopposed=spans))
    result=dict(stage=STAGE,score=24,squad_limit_by_user=13,on_field_limit=l['options']['characterLimit']-4,
        runes=runes,native_wave_spawns=len(births),unit_counts={uid:unit['count'] for uid,unit in units.items()},
        test='single cast with existing first-wave host; incoming damage not settled',
        host=dict(frame=purchase,**place),earliest_ready=tready,affordable_all_relays=allpaid,press=press,
        relays=actions,relays_cost=3*relay.cost,relay_occupies_deployment_slot=False,cells=geo['cells'],
        frost_wait_seconds=270,native_attack_speed_aura=slow,frost=hits,
        comparison_sponsor=dict(reflect_hp=70000,immune_hp=units['enemy_1105_tyokai_2']['hp'],
             secondary_effect='immune to sleep, freeze and stun; no reflected attack'),
        overlaps=windows,
        assumptions=['Eyja cost 19 is the only other purchase. Hero, relays and Eyja deck bonus persist through hits.',
        'Uninterrupted S3 charge and magazine; two stationary Frosts each apply the same non-stacking attack speed debuff.',
        'Other moving enemies are free-flight samples, before Sluggish, enemy attacks and allies. Their crossings are not hit results.',
        'The two Frost traces use the same primary S3 shot clock; each admitted target is hit by the beam; no independent ammo is assigned.'])
    save('s3_plan.json',result)
    print(result['host'],result['earliest_ready'],result['press'],result['relays'],result['frost'],result['overlaps'])

if __name__=='__main__':
    main()
