"""Per-target H5-1 damage budgets, conditional on the specified geometry and survival."""
import itertools
import json
from collections import Counter
from statistics import mean

from opening_search import OUT, RUNES, STAGE, groups_and_schedule, save
from arkengine.aphris_magazine import run_aphris_magazine
from arkengine.aphris_relays import AphrisRelays
from arkengine.area_caster_skills import sampling_penetration
from arkengine.caster_cast import run_committed_cast
from arkengine.caster_catalog import resolve_caster_loadout
from arkengine.caster_prefabs import caster_prefab_evidence
from arkengine.caster_ranges import skill_range_cells
from arkengine.damage import ordinary_arts_hit
from arkengine.eyja_aura import FlameBreath
from arkengine.fixed import ONE, mul
from arkengine.opening_scene import OpeningScene, PinnedTables
from arkengine.passenger_storm import passenger_boards, storm_pulse
from arkengine.volley_damage import _raw_f32


def blackboard(effect):
    return {b['key']:b['value'] if b['valueStr'] is None else b['valueStr'] for b in effect['blackboard']}


def enemies(scene, effects, births):
    count=Counter(b['enemy_key'] for b in births)
    result={}
    for uid,n in count.items():
        enemy=scene.enemies[uid]
        attrs=enemy['attributes']
        ratios=Counter()
        for e in effects:
            b=blackboard(e)
            if e['key']=='enemy_attribute_additive_mul' and ('enemy' not in b or uid in b['enemy'].split('|')):
                ratios.update({k:v for k,v in b.items() if k!='enemy'})
        result[uid]=dict(name=enemy['name']['m_value'],count=n,level=enemy['levelType']['m_value'],
            motion=enemy['motion']['m_value'],hp=round(attrs['maxHp']['m_value']*(1+ratios['max_hp'])),
            base_def_after_runes=round(attrs['def']['m_value']*(1+ratios['def'])),
            res=attrs['magicResistance']['m_value'],routes=[(b['frame'],b['route_index']) for b in births if b['enemy_key']==uid])
    return result


def card_and_evidence(t,slot):
    c=resolve_caster_loadout(t,'谬因',slot,'Y')
    e=caster_prefab_evidence(t,c['operator_id'],slot,module_id=c['module'],module_level=c['module_level'])
    return c,e


def main():
    t=PinnedTables()
    s=t.read('excel/crisis_v2_table.json')['recalRuneData']['seasons']['recalRune_season_1']['stages'][STAGE]
    l=t.read('levels/'+s['levelId'].lower()+'.json')
    db={r['Key']:r['Value'][0]['enemyData'] for r in t.read('levels/enemydata/enemy_database.json')['enemies']}
    scene=OpeningScene(s,l,db,[],{},{},t.source)
    groups,births=groups_and_schedule(s,scene,t)
    effects=[effect for k in RUNES for effect in s['runes'][k]['packedRune']['runes']]
    units=enemies(scene,effects,births)
    atk_factor=1+next(blackboard(e)['atk'] for e in effects if e['key']=='char_attribute_additive_mul')
    frost=next(blackboard(e) for e in effects if blackboard(e).get('key')=='damage_scale[type]')
    aura=FlameBreath.from_card(t,resolve_caster_loadout(t,'艾雅法拉',3,'X'))
    eyja=aura.bonus('CASTER',owner_on_field=False)/ONE
    c2,e2=card_and_evidence(t,2)
    c3,e3=card_and_evidence(t,3)
    relay=AphrisRelays(t,c2,e2)
    pen=sampling_penetration(c2,e2)
    pulses=run_committed_cast(t,e2,horizon=300)['channel_pulse_frames']
    factor=next(b['value'] for b in c2['skill_row']['blackboard'] if b['key']=='atk_scale')
    # Apply the map modifier to the panel first. S3's magazine routine applies
    # its own skill/relay bonuses, so translate Eyja into the skill ATK bucket.
    def series(res,pre,buff,use_relay):
        c=dict(c3,panel_attributes=dict(c3['panel_attributes'],atk=c3['panel_attributes']['atk']*pre))
        evidence=dict(e3,skill_blackboard=[dict(b,value=b['value']+buff) if b['key']=='atk' else b for b in e3['skill_blackboard']])
        event=dict(frame=0,rows=8,cols=12,placement=dict(row=2,col=5,direction='LEFT'),
            relays=[dict(relay='turn',row=2,col=4,direction='UP')] if use_relay else [],
            target=dict(row=3 if use_relay else 2,col=4,hp=1000000,resistance=res))
        replay=run_aphris_magazine(t,c,evidence,event)
        assert len(replay['hits'])==20 and replay['hits'][-1]['remaining_ammo']==0
        attack=mul(_raw_f32(c2['panel_attributes']['atk']*pre),ONE+_raw_f32(buff)+(_raw_f32(relay.atk_bonus) if use_relay else 0))
        hit=ordinary_arts_hit(attack_raw=mul(attack,_raw_f32(factor)),resistance_raw=_raw_f32(res),
            fixed_res_penetration_raw=_raw_f32(pen),hp_raw=1000000*ONE)
        return dict(s2=sum(hit.damage_raw for _ in pulses)/ONE,s3=sum(h['damage_q32'] for h in replay['hits'])/ONE,
            shots=len(replay['hits']),first_to_last_s3_hit_frames=replay['hits'][-1]['impact_frame']-replay['hits'][0]['impact_frame'])
    cache={}
    for label,pre,buff in [('solo',1,0),('h5',atk_factor,eyja)]:
        for res in sorted({e['res'] for e in units.values()}):
            for active in [False,True]:
                cache[label,res,active]=series(res,pre,buff,active)
    budgets=[]
    for uid,e in units.items():
        for far in ([False,True] if uid==frost['enemy'] else [False]):
            ratio=1-frost['damage_resistance'] if far else 1
            base=cache['h5',e['res'],True]
            budgets.append(dict(uid=uid,name=e['name'],outside_frost=far,hp=e['hp'],res=e['res'],
                s2=base['s2']*ratio,s3=base['s3']*ratio))
    geometry=skill_range_cells(t,c3,dict(rows=8,cols=12,placement=dict(row=2,col=5,direction='LEFT'),
        relays=[dict(relay='a',row=2,col=4,direction='UP'),dict(relay='b',row=5,col=4,direction='RIGHT')]))
    assert all(tuple(l['routes'][r]['startPosition'][k] for k in ('row','col')) in geometry['cells'] for r in (1,2,3))
    assert all(scene.tile(r,c)['buildableType'] in ('MELEE','RANGED') for r,c in ((2,4),(5,4)))
    # Enumerate the eight equally likely first-target choices in a two-target storm.
    # Both A1s are alive through this one charge; marks and HP update at each hit.
    passenger=resolve_caster_loadout(t,'异客',3,'X')
    _,talents,trait=passenger_boards(t,passenger)
    bb={b['key']:b['value'] for b in passenger['skill_row']['blackboard']}
    assert 'skill@chain.atk_scale' not in trait or trait['skill@chain.atk_scale']==trait['attack@chain.atk_scale']
    # No nearby enemy: use the real isolated bonus together with Eyja's deck buff.
    talents=[talents[0],dict(talents[1],atk=talents[1]['atk']+eyja)]
    passenger=dict(passenger,panel_attributes=dict(passenger['panel_attributes'],atk=passenger['panel_attributes']['atk']*atk_factor))
    a1=units['enemy_1041_lazerd']
    live=[dict(id=k,row=r,col=3,radius=.1,spawn=0,hp=a1['hp'],max_hp=a1['hp'],res=a1['res']) for k,r in [('A',5),('B',6)]]
    cells=skill_range_cells(t,passenger,dict(placement=dict(row=2,col=3,direction='RIGHT'),rows=8,cols=12,
        area='storm',target_tile=dict(row=5,col=3)))['cells']
    class Draw:
        def __init__(self,index):
            self.index=index
        def select_targets(self,rows,n):
            assert n==1 and len(rows)==2
            return [rows[self.index]]
    samples=[]
    for draws in itertools.product((0,1),repeat=8):
        hp={r['id']:a1['hp']*ONE for r in live}
        marks={}
        for i,draw in enumerate(draws,1):
            hits,why=storm_pulse(passenger,bb,trait,talents,hp,marks,15*i,live,cells,born=0,isolated=True,
                stream=Draw(draw),step=_raw_f32(t.fixed_timestep()))
            assert not why and len(hits)==2 and min(hp.values())>0
        samples.append([a1['hp']-hp[k]/ONE for k in ('A','B')])
    expected=dict(equal_weight_branches=len(samples),per_a1_mean=mean(a for a,b in samples),per_a1_min=min(a for a,b in samples),
        per_a1_max=max(a for a,b in samples),pair_mean=mean(a+b for a,b in samples))
    template=t.read('battle/buff_template_data.json')
    assert all('ON_TAKE_DAMAGE' in template[key]['eventToActions'] for key in ('inverse_damage[type]','damage_scale[type]'))
    save('damage-results.json',dict(rune_ids=RUNES,hidden_groups=groups,enemy_types=units,
        solo_reference=[dict(res=res,relay=active,**val) for (k,res,active),val in cache.items() if k=='solo'],
        h5_reference=[dict(res=res,relay=active,**val) for (k,res,active),val in cache.items() if k=='h5'],
        h5_single_target_budgets=budgets,passenger_s3_two_a1=expected,s3_test_geometry=geometry,
        notes=['Uncapped total conditional on uninterrupted casts and a continuously valid target. No kill or reflection simulated.',
        'Fractional preprocessed panel retained before final HUD rounding. Frost near/far uses damage source relative to the receiver.',
        'S3 uses one active relay upstream of the target. Additional upstream relays do not add extra hits after the native cap of one.']))
    print([(r['name'],r['outside_frost'],round(r['s2']),round(r['s3'])) for r in budgets])
    print(expected)

if __name__=='__main__':
    main()
