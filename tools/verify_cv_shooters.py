"""Bind real CV normal-stage wave actions to routes, enemy rows and official abilities.

Inputs are pinned configuration, not observations of movement, HP, or an absolute clock.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

TOOLS=Path(__file__).resolve().parent
sys.path.insert(0,str(TOOLS))
from inventory_blacksteel import load_table
from verify_egun_attack import direct_child, load_bundle
from verify_projectile_gates import ROOT, RUN, CompressionHelper, CompressionFlags, decompress_lz4ak, require

CV=ROOT/'runs/2026-11-18-blacksteel'
DATA=ROOT/'runs/2026-11-17-phase1/gamedata-current'
COMMIT='7e560050b03c34661db1d322d008733072352b2a'
PREFIX=f'https://raw.githubusercontent.com/Kengxxiao/ArknightsGameData/{COMMIT}/zh_CN/gamedata/'
CASES={'act28side_04':('CV-4','enemy_1356_egun',3,'d2a92a7b3cd4f1c193eeb64fce0b9867bf8c45d983ceebbde6879c50f19e4af7'),
       'act28side_ex08':('CV-EX-8','enemy_1356_egun_2',12,'2e7a78ba86c49f23613e865b8d94a35658a9e23d8d432c37766f9d75edbbf084')}


def corpus(folder,file,rel,digest):
    m=json.loads((folder/'manifest.json').read_bytes());r,=m['sources'];raw=(folder/file).read_bytes()
    require(m['commit']==COMMIT and m['status']=='retrieved_not_simulated' and m['server']=='zh_CN','Snapshot mismatch')
    require(r['file']==file and r['url']==r['resolved_url']==PREFIX+rel and len(raw)==r['bytes'] and hashlib.sha256(raw).hexdigest()==r['sha256']==digest,'Stage blob mismatch')
    return json.loads(raw)


def spawn_rows(level,uid):
    """Only unconditional, main-wave SPAWN actions; reject unhandled structures."""
    require(level.get('branches') in (None,{}) and not level.get('enemies'), 'Unchecked branches or inline enemies')
    ref,=[r for r in level['enemyDbRefs'] if r['id']==uid]
    require(ref['useDb'] is True and ref['level']==0 and ref['overwrittenData'] is None, 'Unsupported enemy override')
    result=[]; other=[]
    for wi,wave in enumerate(level['waves']):
        for fi,frag in enumerate(wave['fragments']):
            for ai,a in enumerate(frag['actions']):
                if a['key']!=uid:continue
                ptr=f'/waves/{wi}/fragments/{fi}/actions/{ai}'
                if a['actionType']!='SPAWN':
                    require(a['actionType']=='DISPLAY_ENEMY_INFO','Unknown shooter action '+ptr)
                    other.append(dict(pointer=ptr,action_type=a['actionType']));continue
                require(a['managedByScheduler'] is True and a['randomType']==a['refreshType']=='ALWAYS' and not any(a[k] for k in ('randomSpawnGroupKey','randomSpawnGroupPackKey','hiddenGroup')), 'Conditional spawn')
                i=a['routeIndex'];require(type(i) is int and 0<=i<len(level['routes']),'Invalid route index')
                require(type(a['count']) is int and a['count']>0 and a['preDelay']>=0 and a['interval']>=0,'Bad spawn count or delay')
                result.append(dict(pointer=ptr,action=a,route_pointer=f'/routes/{i}',route=level['routes'][i],wave_pre_delay=wave['preDelay'],fragment_pre_delay=frag['preDelay']))
    return dict(ref=ref,spawns=result,non_spawns=other,count=sum(r['action']['count'] for r in result))


def official_enemies():
    d=ROOT/'runs/2026-11-17-H9-6-independent/official-assets'; raw=(d/'hot_update_list.json').read_bytes();h=hashlib.sha256(raw).hexdigest();c=json.loads(raw);ver=json.loads((d/'version.json').read_bytes())
    require(ver['clientVersion']=='2.7.91' and c['versionId']==ver['resVersion'] and h=='fbcc848ed5900ee3e486d68e12d2ee788f37eb02f4e4af23a800afc71e163868','Official version')
    CompressionHelper.DECOMPRESSION_MAP[CompressionFlags.LZHAM]=decompress_lz4ak
    return load_bundle('official-enemies-14','battle/enm_pfb_14.ab',{r['name']:r for r in c['abInfos']},ver,h),ver


def game_objects(b,top,path):
    for name in path.split('/'):top=direct_child(b,top,name)
    return [(p['component']['m_PathID'],b.tree(p['component'])) for p in top['m_Component'] if 'm_Script' in b.tree(p['component'])]


def abilities(b,uid,enemy,buffs):
    _,root=b.component('dyn/battle/prefabs/enemies/'+uid+'.prefab','_modes');top=b.tree(root['m_GameObject']);p,=root['_modes'];mode=b.tree(p);atk=b.tree(mode['_attack']);require(atk['m_Enabled']==1 and mode['_attack']==mode['_combat'] and atk['_projectileKey']=='projectile_enemy_egun','Attack binding')
    skill,=enemy['skills'];require(skill['prefabKey']=='AddEnergy','Skill identity'); sid,s=next_component(game_objects(b,top,'Skills/'+skill['prefabKey']),'_activeBuffs');active,=s['_activeBuffs']
    sel,=game_objects(b,top,'Skills/AddEnergy/Selector');require(sel[0]==s['_selector']['m_PathID'] and s['_selector']['m_FileID']==0 and s['_animKey']=='Skill' and '_projectileKey' not in s,'Charge is not an attack projectile')
    require(active['buffKey']==active['templateKey']=='enemy_egun_s_1','Skill buff');area,=buffs[active['templateKey']]['eventToActions']['ON_BUFF_TRIGGER'];given,=area['_buffs'];require(area['$type'].split('+')[-1].startswith('CreateBuffInCircleRange,') and area['_targetOptions']['targetSide']=='ALLY' and given['templateKey']=='enemy_esabr_add_energy','Area action mismatch')
    mark_nodes=game_objects(b,top,'CommonAbilities/Ability0');_,mark=next_component(mark_nodes,'_buffs');marker,=mark['_buffs'];add=buffs[given['templateKey']]['eventToActions']['ON_BUFF_START'];require(add[0]['_buffKeys']==[marker['buffKey']]==['blacksteel_energy[mark]'],'Mark mismatch')
    _,energy=next_component(game_objects(b,top,'Talents/blacksteel_energy'),'_castAbility');grants=game_objects(b,top,'Talents/'+energy['_castAbility']);over,=[(i,t) for i,t in grants if any(a['buffKey']=='act28side_over_energy_buff' for a in t.get('_buffs',[]))];db_buff,=[a for a in over[1]['_buffs'] if a['loadFromDB']];require(energy['_buff']['loadFromDB'] and add[1]['_buffKeys']==[db_buff['buffKey']] and add[3]['_addBlackboardKey']=='add_count' and add[4]['_triggerEnergyBuffAbility'],'Accumulation bindings')
    return dict(attack=mode['_attack'],projectile=atk['_projectileKey'],skill_component=sid,selector_component=sel[0],skill_data=skill,
                buff=active,area_action=area,on_receive=add,receiver_marker=marker['buffKey'],energy_grant_ability=energy['_castAbility'],
                over_energy_component=over[0],database_buff_keys=[energy['_buff']['buffKey'],db_buff['buffKey']],
                confirmed_recipient_ids=None,first_and_last_trigger_frame=None)


def next_component(items,field):
    (i,comp),=[(i,t) for i,t in items if field in t];require(comp['m_Enabled']==1,'Disabled component');return i,comp


def collect():
    stages=corpus(CV/'stage-table','stage.json','excel/stage_table.json','ed2d294569274aea4784ce00ee67e938226eb6bace63c44e2989421840c8e7a7')['stages']
    tables={};sources={}
    for n in ('enemy','buff','character','skill'):
        tables[n],s=load_table(DATA,n);require(s['commit']==COMMIT and s['server']=='zh_CN','Mixed tables');sources[n]=s['sha256']
    b,ver=official_enemies();out=[]
    for key,(code,uid,count,h) in CASES.items():
        row=stages[key]; require(row['code']==code and row['difficulty']=='NORMAL' and row['levelId']=='Activities/act28side/level_'+key,'Stage identity')
        lvl=corpus(CV/key,'level.json','levels/'+row['levelId'].lower()+'.json',h); group=spawn_rows(lvl,uid);require(group['count']==count,'Unexpected shooter count')
        idx,entry=next((i,r) for i,r in enumerate(tables['enemy']['enemies']) if r['Key']==uid);lv,=[v for v in entry['Value'] if v['level']==group['ref']['level']];enemy=lv['enemyData'];require(enemy['prefabKey']=={'m_defined':True,'m_value':uid},'Wrong prefab')
        attrs={k:v['m_value'] for k,v in enemy['attributes'].items() if v['m_defined']};vis=[]
        for token in lvl['predefines']['tokenInsts']:
            if token['inst']['characterKey']!='trap_124_eradio':continue
            require(token['skillIndex']==0 and token['overrideSkillBlackboard'] is None,'Unexpected device configuration')
            opt=tables['character']['trap_124_eradio']['skills'][0]['skillId'];levels=tables['skill'][opt]['levels'];n=token['mainSkillLvl'];require(opt=='sktok_eradio' and type(n) is int and 1<=n<=len(levels),'Invalid device skill')
            vis.append(dict(predefine=token,skill=opt,level_row_1_based=n,skill_row=levels[n-1]))
        out.append(dict(stage=code,stage_entry=key,stage_name=row['name'],level_id=row['levelId'],level_sha256=h,enemy_id=uid,base_attributes=attrs,enemy_table_pointer=f'/enemies/{idx}',talent_blackboard=enemy['talentBlackboard'],range=enemy['rangeRadius'],waves=group,devices=vis,stage_runes=lvl['runes'],abilities=abilities(b,uid,enemy,tables['buff']),absolute_spawn_frames=None))
    return dict(scope='CV normal original comparison stages only; not CC6. Config grouping is not a simulation.',commit=COMMIT,official_version=ver,official_enemy_sha256=b.sha,table_hashes=sources,stages=out)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);g=p.add_mutually_exclusive_group(required=True);g.add_argument('--out',type=Path);g.add_argument('--compare',type=Path);a=p.parse_args()
    data=(json.dumps(collect(),ensure_ascii=False,indent=2)+'\n').encode()
    if a.out:
        with a.out.open('xb') as f:f.write(data)
    else:require(a.compare.read_bytes()==data,'CV evidence changed')
    print('PASS: CV-4 and CV-EX-8 normal routes, base stats, device rows and official energy bindings')
