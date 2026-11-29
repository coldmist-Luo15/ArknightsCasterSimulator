"""Conditional H5-1 opening route / beam experiment using the repository components."""
import json
import sys
from collections import Counter
from itertools import product
from pathlib import Path

OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(OUT.parents[1]))
from arkengine.aphris_relays import AphrisRelays
from arkengine.caster_cast import run_committed_cast
from arkengine.caster_catalog import resolve_caster_loadout
from arkengine.caster_prefabs import caster_prefab_evidence
from arkengine.caster_ranges import DIRECTION, skill_range_cells
from arkengine.caster_start import resolve_cast_start
from arkengine.damage import ordinary_arts_hit
from arkengine.eyja_aura import FlameBreath
from arkengine.fixed import ONE
from arkengine.enemy_speed import movement_cap, scaled_move_attribute
from arkengine.natural_cost import NaturalCostClock
from arkengine.opening_scene import OpeningScene, PinnedTables
from arkengine.opening_spawns import native_wave_schedule
from arkengine.routes import compile_route
from arkengine.skill_recovery import deploy_skill
from arkengine.stage_route_cursor import StageRouteCursor, stage_navigation
from arkengine.volley_damage import _raw_f32

STAGE = 'level_recalrune_01-03'
APHRIS = 'char_4229_aphris'
RUNES = ['base','token_build_b','enemy_speed_b','enemy_silenceImmue_a','emppnt_level_up_2',
         'airforce_frost_2','airforce_lazerd_2','char_respawntime_2','tyokai_fightback_3',
         'enemy_attri_atk_2','defdrn_up_2','emppnt_more_2','global_squadnum_2','char_exclude_tavasn_3']
ROSTER = [('谬因',2,'Y'),('艾雅法拉',3,'X'),('逻各斯',3,'D'),('圣聆初雪',3,'Y'),
          ('荒芜拉普兰德',1,'X'),('莫斯提马',3,'Y'),('澄闪',3,'Y')]


def save(name, data):
    (OUT / name).write_text(json.dumps(data,ensure_ascii=False,indent=2), encoding='utf-8')


def groups_and_schedule(stage, scene, tables):
    enabled = set()
    for rid in sorted(RUNES, key=lambda key: stage['runes'][key]['sortId']):
        for effect in stage['runes'][rid]['packedRune']['runes']:
            if effect['key'] in ('level_hidden_group_enable','level_hidden_group_disable'):
                name = effect['blackboard'][0]['valueStr']
                if effect['key'].endswith('enable'):
                    enabled.add(name)
                else:
                    enabled.discard(name)
    level = scene.level
    admitted=set()
    for wi,w in enumerate(level['waves']):
        for fi,fragment in enumerate(w['fragments']):
            for ai,act in enumerate(fragment['actions']):
                assert not act['randomSpawnGroupKey'] and not act['randomSpawnGroupPackKey']
                if act.get('isValid',True) and act['managedByScheduler'] and (not act['hiddenGroup'] or act['hiddenGroup'] in enabled):
                    admitted.add((wi,fi,ai))
    def delay(enemy, route_index):
        unit = scene.enemies[enemy]
        f = tables.enemy_birth(unit['prefabKey']['m_value'] or enemy)
        if f['_onlyDelayToBornOnTileStart'] and scene.tile(**level['routes'][route_index]['startPosition'])['tileKey'] not in ('tile_start','tile_flystart'):
            return 0
        return f['_delayToBorn']
    schedule=native_wave_schedule(level,delay,tables.fixed_timestep(),admitted=admitted)
    assert schedule['pending'] is None, schedule['pending']
    return sorted(enabled),[e for e in schedule['events'] if e['kind']=='spawn']


def first_soldiers(scene,tables,births,scale):
    dt=tables.fixed_timestep()
    nav=stage_navigation(scene)
    tracks={}
    for b in births:
        if b['route_index'] not in (10,11,12):
            continue
        key=b['enemy_key']
        route=compile_route(scene,b['route_index'],key)
        assert not any(route['spawn_random_range'].values()) and not any(route['spawn_offset'].values())
        assert not any(cmd.get('randomize_reach_offset') for cmd in route['commands'])
        assert tables.enemy_birth(key)['_delayToBorn']==0
        pos=tuple(route['start'][axis] for axis in ('row','col'))
        cursor=StageRouteCursor(route,route['commands'][0]['source'],pos,(0,0),tables.enemy_steering(key),dt,{},[],nav)
        cap=movement_cap(scaled_move_attribute(route['base_move_speed'],_raw_f32(scale)),route['level_move_multiplier'])
        track={b['frame']:pos,b['frame']+1:pos}
        for frame in range(b['frame']+2,5000):
            _,escaped=cursor.step(frame,b['instance_id'],cap)
            if escaped:
                break
            track[frame]=tuple(round(v) for v in cursor.position)
        else:
            raise ValueError('route still open')
        tracks[b['route_index']]=track
    assert len(tracks)==3
    return tracks


def placements(tables,card,scene,rows,cols):
    for row,col in product(range(rows),range(cols)):
        if scene.tile(row,col)['buildableType']!='RANGED':
            continue
        for direction in DIRECTION:
            host=dict(row=row,col=col,direction=direction)
            def beam(relays):
                return skill_range_cells(tables,card,dict(placement=host,rows=rows,cols=cols,
                    allied_turns=relays,relays=relays))['cells']
            line=beam([])
            yield host,None,line
            for rr,cc in line[1:]:
                if scene.tile(rr,cc)['buildableType'] not in ('RANGED','MELEE','ALL'):
                    continue
                for face in DIRECTION:
                    relay=dict(row=rr,col=cc,direction=face,relay='turn')
                    cells=beam([relay])
                    if cells!=line:
                        yield host,relay,cells


def local_cast(tables,stage,scene,card,ev,tracks,winner,actions,period):
    deploy,put,press=actions
    host=winner['host']
    assert scene.tile(host['row'],host['col'])['buildableType']=='RANGED'
    fees=NaturalCostClock(period,tables.fixed_timestep())
    relay=AphrisRelays(tables,card,ev)
    gauge,_=deploy_skill(tables,card,deploy['frame'])
    budget=scene.level['options']['initialCost']
    steps=[]
    for f in range(press['frame']+1):
        budget+=fees.advance(f)
        before=budget
        if f>deploy['frame']:
            gauge.state.advance(gauge.step)
        if f==deploy['frame']:
            budget-=int(card['panel_attributes']['cost'])
            assert budget>=0
            step=dict(operation='部署谬因（二技能）',**host)
        elif f==put['frame']:
            budget=relay.deploy(f,put,scene,host,budget)
            assert relay.events[-1]['kind']=='relay_deploy',relay.events[-1]
            step=dict(operation='部署中继器',**{k:put[k] for k in ('row','col','direction')})
        elif f==press['frame']:
            start=resolve_cast_start(tables,ev,frame=f,phase='after_tick',sp=gauge.state.points,
                owner_state='idle',direction=host['direction'],facing='Back' if host['direction']=='UP' else 'Front')
            assert start['cast_frame'] is not None
            step=dict(operation='谬因开启二技能')
        else:
            continue
        steps.append(dict(frame=f,cost=f'{before} → {budget}',cost_bar=fees.bar(budget,99),**step))
    effects=stage['runes']
    base_ko=next(b['value'] for e in effects['base']['packedRune']['runes'] if e['key']=='char_attribute_additive_mul' for b in e['blackboard'] if b['key']=='atk')
    hp_buff=next(b['value'] for e in effects['enemy_speed_b']['packedRune']['runes'] for b in e['blackboard'] if b['key']=='max_hp')
    eyja=resolve_caster_loadout(tables,'艾雅法拉',3,'X')
    aura=FlameBreath.from_card(tables,eyja)
    attrs=scene.enemies['enemy_1037_lunsbr']['attributes']
    hp=_raw_f32(attrs['maxHp']['m_value']*(1+hp_buff))
    resistance=_raw_f32(attrs['magicResistance']['m_value'])
    ability=next(b['value'] for b in card['skill_row']['blackboard'] if b['key']=='atk_scale')
    # Rune pre-processing precedes on-field/deck percentage buffs. The Lv89
    # Sbell reference reads ATK 889 with Eyja X3 (1024 x 0.7 x 1.24).
    prepared=dict(card,panel_attributes=dict(card['panel_attributes'],
        atk=card['panel_attributes']['atk']*(1+base_ko)))
    attack=aura.source_attack(tables,prepared,owner_on_field=False,
        other_atk_ratio=_raw_f32(relay.atk_bonus),scale=_raw_f32(ability))
    cells=set(winner['cells'])
    offsets=[f-press['frame'] for f in winner['pulse_frames']]
    def test(button):
        remaining={r:hp for r in tracks}
        lethal={}
        for offset in offsets:
            f=button+offset
            for r,path in tracks.items():
                if r in lethal or path.get(f) not in cells:
                    continue
                hit=ordinary_arts_hit(attack_raw=attack,hp_raw=remaining[r],resistance_raw=resistance)
                remaining[r]=hit.hp_after_raw
                if not hit.alive_after:
                    lethal[r]=f
        return lethal
    kills=test(press['frame'])
    lo=hi=press['frame']
    # Only the button changes. Limit to frames with the already-paid relay still alive for all pulses.
    while lo>put['frame']+1 and len(test(lo-1))==3:
        lo-=1
    while hi+1+offsets[-1]<put['frame']+relay.duration and len(test(hi+1))==3:
        hi+=1
    return dict(first_three_hp=hp/ONE,arts_packet=ordinary_arts_hit(attack_raw=attack,hp_raw=hp,resistance_raw=resistance).damage_raw/ONE,
        hp_zero_by_route=kills,local_press_window=[lo,hi] if len(kills)==3 else None,steps=steps,
        assumptions=['Only S2 damage on three unopposed authored ground routes. Host and relay survive; cast uninterrupted.',
        'Map ATK preprocessing x0.70; Eyja deck and relay ATK bonuses add on the prepared panel. Fractional panel retained. No ordinary attacks or enemy attacks.',
        'No other deployed operator and no enemy control/route changes. Frame zero is first native fragment start.'])


def main():
    tables=PinnedTables()
    stage=tables.read('excel/crisis_v2_table.json')['recalRuneData']['seasons']['recalRune_season_1']['stages'][STAGE]
    level=tables.read('levels/'+stage['levelId'].lower()+'.json')
    database={e['Key']:e['Value'][0]['enemyData'] for e in tables.read('levels/enemydata/enemy_database.json')['enemies']}
    # Only birth delays of other enemies are read here. Route integration is limited to the unmodified soldier DB row.
    scene=OpeningScene(stage,level,database,[],{},{},tables.source)
    groups,births=groups_and_schedule(stage,scene,tables)
    speed=stage['runes']['enemy_speed_b']['packedRune']['runes'][0]['blackboard'][0]['value']
    tracks=first_soldiers(scene,tables,births,speed)
    routes=sorted(tracks)
    dt=tables.fixed_timestep()
    card=resolve_caster_loadout(tables,APHRIS,2,'Y')
    ev=caster_prefab_evidence(tables,APHRIS,2,module_id=card['module'],module_level=3)
    device=AphrisRelays(tables,card,ev)
    grid=level['mapData']['map']
    layouts=list(placements(tables,card,scene,len(grid),len(grid[0])))
    pulses={d:run_committed_cast(tables,ev,horizon=300,direction=d,facing='Back' if d=='UP' else 'Front')['channel_pulse_frames'] for d in DIRECTION}
    per_stage={}
    for extra in [None,'global_costrecovery_2','global_costrecovery_3']:
        runes=[*RUNES, *([extra] if extra else [])]
        mutex=[stage['runes'][k]['exclusiveGroupId'] for k in runes if stage['runes'][k]['exclusiveGroupId']]
        assert len(mutex)==len(set(mutex))
        score=sum(stage['runes'][k]['score'] for k in runes)
        period=stage['runes'][extra]['packedRune']['runes'][0]['blackboard'][0]['value'] if extra else 1
        timer=NaturalCostClock(level['options']['costIncreaseTime']*period,dt)
        fee=int(card['panel_attributes']['cost'])
        deploy=timer.credit_frame(fee-level['options']['initialCost'])
        relay_frame=timer.credit_frame(fee+device.cost-level['options']['initialCost'])
        gauge,_=deploy_skill(tables,card,deploy)
        ready=deploy
        while gauge.state.points<gauge.state.cost:
            ready+=1
            gauge.state.advance(gauge.step)
        best={}
        for host,relay,cells in layouts:
            cells=set(cells)
            trajectory=[[int(track.get(f) in cells) for f in range(max(track)+1)] for track in (tracks[r] for r in routes)]
            offsets=pulses[host['direction']]
            # Search button frames in steps of five. Require any relay to be ready for the entire channel.
            start=max(ready,relay_frame if relay else 0)
            last=min(max(t) for t in tracks.values())-offsets[-1]
            for button in range(start,last+1,5):
                hits=[sum(path[button+offset] for offset in offsets) for path in trajectory]
                frost=sum((level['routes'][r]['startPosition']['row'], level['routes'][r]['startPosition']['col']) in cells for r in (1,2,3))
                rank=(min(hits),sum(hits),frost,-button)
                bucket='relay' if relay else 'straight'
                if bucket in best and rank<=best[bucket][0]:
                    continue
                best[bucket]=rank,dict(host=host,relay=relay,button=button,pulse_hits=hits,stationary_frost_on_line=frost,
                    cells=sorted(cells),pulse_frames=[button+f for f in offsets])
        if best:
            winner=max(best.values(),key=lambda v:v[0])[1]
            actions=[dict(operator_id=APHRIS,frame=deploy,**winner['host'])]
            if winner['relay']:
                # Place during the first paid cycle when possible, otherwise just before pressing.
                put=max(relay_frame,winner['button']-5)
                assert put+device.duration>winner['pulse_frames'][-1]
                actions.append(dict(operator_id=APHRIS,frame=put,kind='relay_deploy',**winner['relay']))
            actions.append(dict(operator_id=APHRIS,kind='skill',frame=winner['button'],phase='after_tick'))
            req=dict(scene_model='caster_combat',stage_id=STAGE,squad=[dict(operator=a,skill=b,module=c) for a,b,c in ROSTER],
                actions=actions,clock=dict(fragment_start_frame=0,cost_input_order='cost_before_input',spawn_schedule='native_wave'),
                movement=dict(first_born_tick_delay_frames=1),recal_rune_ids=runes)
            save(f'request-{score}.json',req)
            sample=local_cast(tables,stage,scene,card,ev,tracks,winner,actions,period) if winner['relay'] else None
            if sample:
                save(f'local-{score}.json',sample)
                save(f'axis-{score}.json',dict(title=f'全息 H5-1 {score} 级候选开局（局部试算）',
                    setup='七人编队。谬因 S2 Y3 首发，艾雅法拉 X3 编队提供炎息。采用原图地面路线及本档回费。',
                    result='仅复核首批三名士兵与一次光束。假定谬因存活且施法不中断，未结算全关。',steps=sample['steps']))
        per_stage[score]=dict(runes=runes,deploy=deploy,ready=ready,relay_affordable=relay_frame,
            results={k:v[1] for k,v in best.items()})
    save('opening-results.json',dict(stage=STAGE,scope='first three swordsmen; uninterrupted S2; path occupancy only',
        groups=groups,spawn_count=len(births),spawn_by_enemy=Counter(e['enemy_key'] for e in births),
        routes=routes,first_spawn={r:min(tracks[r]) for r in routes},unopposed_exit={r:max(tracks[r])+1 for r in routes},
        layout_count=len(layouts),by_score=per_stage))
    for score,res in per_stage.items():
        print(score,res['deploy'],res['ready'],res['relay_affordable'],[(k,v['host'],v['relay'],v['button'],v['pulse_hits'],v['stationary_frost_on_line']) for k,v in res['results'].items()])
    print('routes',[(r,min(tracks[r]),max(tracks[r])+1) for r in routes],'scheduled',len(births))

if __name__=='__main__':
    main()
