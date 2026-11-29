"""24级 F11 艾雅法拉火山首发。局部原图路线试算，只计前三兵受到的火山伤害。"""
import math
from types import SimpleNamespace

from opening_search import (STAGE, PinnedTables, OpeningScene, groups_and_schedule,
    resolve_caster_loadout, caster_prefab_evidence, StageRouteCursor, stage_navigation,
    compile_route, movement_cap, scaled_move_attribute, _raw_f32, ONE, NaturalCostClock,
    deploy_skill, resolve_cast_start, ordinary_arts_hit, save)
from arkengine.attack_range import circle_in_range, range_cells
from arkengine.caster_runtime import default_attack
from arkengine.eyja_aura import FlameBreath
from arkengine.eyja_volcano import _arrival
from arkengine.mystic_timing import fixed_wait_frames
from arkengine.baked_mount import single
from arkengine.fixed import mul
from arkengine.caster_equipment_traits import _trait_values


def main():
    t = PinnedTables()
    stage = t.read('excel/crisis_v2_table.json')['recalRuneData']['seasons']['recalRune_season_1']['stages'][STAGE]
    level = t.read('levels/'+stage['levelId'].lower()+'.json')
    db = {r['Key']:r['Value'][0]['enemyData'] for r in t.read('levels/enemydata/enemy_database.json')['enemies']}
    scene = OpeningScene(stage,level,db,[],{},{},t.source)
    groups, births = groups_and_schedule(stage,scene,t)
    ticks = t.fixed_timestep()
    stop = 1350
    nav = stage_navigation(scene)
    tracks, units, radii = {}, {}, {}
    for b in births:
        if b['frame']>stop:
            break
        key = b['instance_id']
        uid = b['enemy_key']
        route = compile_route(scene,b['route_index'],uid)
        assert t.enemy_birth(uid)['_delayToBorn']==0 and not any(route['spawn_random_range'].values())
        assert not any(route['spawn_offset'].values()) and not any(c.get('randomize_reach_offset') for c in route['commands'])
        start = (route['start']['row'],route['start']['col'])
        notes = []
        cursor = StageRouteCursor(route,route['commands'][0]['source'],start,(0,0),t.enemy_steering(uid),ticks,{},notes,nav)
        cap = movement_cap(scaled_move_attribute(route['base_move_speed'],_raw_f32(.6)),route['level_move_multiplier'])
        path = {b['frame']:start,b['frame']+1:start}
        for f in range(b['frame']+2,stop+1):
            _,escaped = cursor.step(f,key,cap)
            if escaped:
                break
            path[f]=cursor.position
        assert not notes, notes
        tracks[key]=path
        units[key]=dict(id=key,prefab=uid,tile_z=0,airborne=route['motion_mode']=='FLY',
            route=b['route_index'],born=b['frame'])
        radii[key]=t.enemy_circle(uid)
    host=dict(row=5,col=10,direction='LEFT',tile_z=-.4)
    assert scene.tile(host['row'],host['col'])['buildableType']=='RANGED'
    card=resolve_caster_loadout(t,'艾雅法拉',3,'X')
    ev=caster_prefab_evidence(t,card['operator_id'],3,module_id=card['module'],module_level=3)
    rows,cols=len(level['mapData']['map']),len(level['mapData']['map'][0])
    cells=range_cells(card['skill_range'],host,rows,cols)
    data=card['panel_attributes']; board={r['key']:r['value'] for r in ev['skill_blackboard']}
    deploy=NaturalCostClock(2,ticks).credit_frame(int(data['cost'])-level['options']['initialCost'])
    ready={}
    for roll in range(10,20):
        g,_=deploy_skill(t,card,deploy)
        g.state.points+=roll
        f=deploy
        while g.state.points<g.state.cost:
            f+=1
            g.state.advance(g.step)
        ready[roll]=f
    press=max(ready.values())+1
    mode=resolve_cast_start(t,ev,frame=press,phase='after_tick',sp=80,owner_state='idle')['spell_frame']
    t0=mode+1
    interval=single(single(data['baseAttackTime']+board['base_attack_time'])*100/data['attackSpeed'])
    period=fixed_wait_frames(single(interval/ticks))
    atk=mul(_raw_f32(data['atk']*.7),ONE+_raw_f32(board['atk'])+FlameBreath.from_card(t,card).ratio)
    pen=_raw_f32(_trait_values(card).get('magic_resist_penetrate_fixed',0))
    dmg=ordinary_arts_hit(attack_raw=atk,hp_raw=9600*ONE,resistance_raw=-pen).damage_raw
    count=math.ceil(9600*ONE/dmg)
    projectile=default_attack(t,card['operator_id'],1)['fields']['_projectileKey']
    speeds={part['fields']['_speed'] for obj in ev['projectiles'][projectile].values()
            for part in obj['components'] if part['script']=='ParacurveMovement'}
    speed,=speeds
    def target_at(k,f,*,projectile_born):
        pos=tracks[k].get(f if units[k]['born']<=projectile_born else f-1)
        return dict(units[k],row=pos[0],col=pos[1]) if pos else None
    world=SimpleNamespace(by_id=target_at)
    focus={k for k,v in units.items() if v['route'] in (10,11,12)}
    arrivals={k:[] for k in focus}
    nmax=0
    samples=[]
    for search in range(t0,stop-period,period+1):
        # After initial poll the attack's zero-post-delay retry is on the coroutine pass.
        eligible=[]
        for k in units:
            at=search if search!=t0 or units[k]['born']<deploy else search-1
            pos=tracks[k].get(at)
            if pos and circle_in_range(*pos,radii[k],cells,box_query=True):
                eligible.append(k)
        # A long-lived frost at F8 supplies a trigger throughout the tested window.
        assert eligible
        nmax=max(nmax,len(eligible))
        release=search+period
        cap=int(board['attack@max_target'])
        targets=sorted(focus.intersection(eligible))
        samples.append(dict(search=search,release=release,all_routes=[units[k]['route'] for k in eligible],guaranteed=len(eligible)<=cap))
        if len(eligible)<=cap:
            for k in targets:
                v=target_at(k,release,projectile_born=release)
                if v:
                    lo,hi=_arrival(t,card,ev,world,host,v,release,stop,speed,release-press)
                    if hi is not None:
                        arrivals[k].append((lo,hi))
        if all(len(v)>=count for v in arrivals.values()):
            break
    finishes={units[k]['route']:sorted(v,key=lambda interval:interval[1])[count-1][1] if len(v)>=count else None for k,v in arrivals.items()}
    proposed_end=max(v for v in finishes.values() if v is not None)
    cannon, = (k for k,v in units.items() if v['route']==9)
    dist=lambda p: math.hypot(p[0]-host['row'],p[1]-host['col'])
    closest=min(dist(p) for f,p in tracks[cannon].items() if deploy<=f<=proposed_end)
    frost_range=min(dist(tracks[k][deploy]) for k in units if units[k]['route'] in (1,2,3))
    output=dict(scope='24级回费减半。只做火山对首批三兵的保守试算。',tile='F11',facing='LEFT',
        deploy=deploy,ready_by_bonus_sp=ready,press=press,mode=mode,damage_per_soldier=dmg/ONE,
        soldier_hp=9600,hits_required=count,attack_period_ticks=period,release_stride_ticks=period+1,
        latest_lethal=finishes,max_eligible_before_clear=nmax,
        nearest_frost_center=frost_range,min_cannon_center_distance_before_clear=closest,
        echo='按原图出生组和每帧自由行进，保留其他敌人为活靶，仅计选靶数不超过6的必得火球。前置普攻一律不计，按最迟弹道抵达核血。',
        conditions=['寒霜减攻速半径2.5、炮击索敌半径2；没有把远程伤害或受击写成全关事件。','只使用艾雅法拉自身 X3 炎息。艾雅法拉存活，已释放弹未丢失。',
        '目标移动沿编写路线，尚无其他干员改变轨迹。<=6个活目标时，在任意取样顺序下都必选。'],
        packets={units[k]['route']:v for k,v in arrivals.items()},searches=samples)
    print({k:v for k,v in output.items() if k not in ('packets','searches')})
    save('eyja_opener.json',output)

if __name__=='__main__':
    main()
