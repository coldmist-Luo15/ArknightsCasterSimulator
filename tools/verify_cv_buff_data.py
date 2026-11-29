"""CV buff definitions, not templates; receiver mark on the unit's common-ability list.

The root table is a pinned public CN configuration export, not an observed DB load.
Frozen native evidence is a conditional, non-hotfix profile, not 2.7.91 code.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

TOOLS=Path(__file__).resolve().parent
sys.path.insert(0,str(TOOLS));sys.path.insert(0,str(TOOLS.parent))
from arkengine.energy_receive import MARK_KEY, OVERLOAD_KEY
from verify_cv_shooters import CASES, COMMIT, CV, DATA, PREFIX, corpus, game_objects, load_table, next_component, official_enemies
from verify_crossbow_family import Native, check_sequences, need, virtual

STACK='act28side_energy_buff'
DATA_HASH='f9c67db93cd9e8d40a3ff76ec6375d232993f1b61f3d277cb96b05e32fe537c3'
SHA=lambda b:hashlib.sha256(b).hexdigest()


def definition(ref, rows):
    """The exact DB-only reference shape exercised here; refuse inline BB overrides."""
    key=ref['buffKey']
    need(ref['loadFromDB']==1 and ref['blackboard']==[] and key in (STACK,OVERLOAD_KEY),'Not one of the supported DB references')
    row=rows.get(key)
    need(isinstance(row,dict) and row.get('buffKey')==key and row.get('loadFromDB') is False and 'attributeModifiers' in row.get('attributes',{}),'Missing independent BuffData row')
    return row


def resources():
    folder=CV/'gamedata-directory';listing=(folder/'directory.json').read_bytes();manifest=json.loads((folder/'manifest.json').read_bytes());r,=manifest['sources']
    url='https://api.github.com/repos/Kengxxiao/ArknightsGameData/contents/zh_CN/gamedata?ref='+COMMIT
    need(manifest['commit']==COMMIT and r['url']==r['resolved_url']==url and SHA(listing)==r['sha256']=='d7f417c826ecb2fee54fe22537d1349bac66d433999dba139acd948ebeb3c036','Directory mismatch')
    entry,=[x for x in json.loads(listing) if x['path']=='zh_CN/gamedata/buff_table.json']
    folder=CV/'buff-data-table';rows=corpus(folder,'buff_table.json','buff_table.json',DATA_HASH);raw=(folder/'buff_table.json').read_bytes()
    blob=hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()
    need(entry['type']=='file' and entry['download_url']==PREFIX+'buff_table.json' and entry['size']==len(raw) and blob==entry['sha'],'Incorrect root-table blob')
    variants={}
    for key,(code,_,_,digest) in CASES.items():
        lvl=corpus(CV/key,'level.json','levels/activities/act28side/level_'+key+'.json',digest)
        for ref in lvl['enemyDbRefs']:
            uid=ref['id']
            if code=='CV-4' or uid=='enemy_1356_egun_2':
                need(ref==dict(id=uid,useDb=True,overwrittenData=None,level=0),'Unsupported map override')
                variants.setdefault(uid,[]).append(code)
    b,ver=official_enemies();enemies,src=load_table(DATA,'enemy');need(src['commit']==COMMIT,'Mixed tables'); out=[]
    for uid,stages in variants.items():
        row,=[r for r in enemies['enemies'] if r['Key']==uid];lv,=[l for l in row['Value'] if l['level']==0];edata=lv['enemyData'];need(edata['prefabKey']==dict(m_defined=True,m_value=uid),'Prefab identity')
        _,root=b.component('dyn/battle/prefabs/enemies/'+uid+'.prefab','_modes');top=b.tree(root['m_GameObject'])
        pid,p=next_component(game_objects(b,top,'CommonAbilities/Ability0'),'_buffs'); mark,=p['_buffs']
        need(root['_commonAbilities']==[dict(m_FileID=0,m_PathID=pid)] and mark['buffKey']==MARK_KEY and mark['loadFromDB']==0,'Root must point directly at inline mark')
        sid,s=next_component(game_objects(b,top,'Talents/blacksteel_energy'),'_castAbility');need(s['_castAbility']=='over_energy','Unexpected cast ability')
        (oid,o,oref),=[(i,t,x) for i,t in game_objects(b,top,'Talents/'+s['_castAbility']) for x in t.get('_buffs',[]) if x['buffKey']==OVERLOAD_KEY]
        need(s['_buff']['buffKey']==STACK and all(definition(x,rows)['templateKey']=='empty' for x in (s['_buff'],oref)),'Data/template disagreement')
        names=[x['key'] for x in edata['talentBlackboard']];need(len(names)==len(set(names)),'Ambiguous talent keys')
        bb={x['key']:x['value'] for x in edata['talentBlackboard'] if x['valueStr'] is None}
        obj=b.objects[pid];script=p['m_Script']; ext=obj.assets_file.externals[script['m_FileID']-1].path
        out.append(dict(enemy=uid,stages=stages,talent_blackboard=bb,root_common_ability=pid,marker_script_ref=script,marker_script_external=ext,
                        marker_fields=list(p)[4:],marker=p['_buffs'][0],attach_on_dummy=p['_attachPassiveBuffsOnDummy'],energy_component=sid,
                        overload_component=oid,db_ref_keys=[s['_buff']['buffKey'],oref['buffKey']],runtime_blackboard=None,observed_mark_at_pulse=None))
    return dict(commit=COMMIT,public_root_table_sha256=DATA_HASH,public_blob=blob,public_root_row_count=len(rows),enemy_table_sha256=src['sha256'],
                official_resources=ver,official_enemy_bundle_sha256=b.sha,definitions={k:rows[k] for k in (STACK,OVERLOAD_KEY)},variants=out)


# A selected conditional call path. Inspect branches and actual slots, not just class names.
WINDOWS={
  76533:{0x2a128dc:'bl #0x2a4eab0'},77670:{0x2a4eb98:'mov x0, x19;bl #0x2a4f31c'},
  77676:{0x2a4f470:'ldr x0, [x19, #0x1a8]',0x2a4f55c:'bl #0x255066c'},
  65031:{0x25d8804:'ldr x9, [x8, #0x340];ldr x1, [x8, #0x348];blr x9;mov w8, #1;strb w8, [x19, #0x25]'},
  76477:{0x2a0d4c0:'mov x0, x19;mov x1, xzr;bl #0x2a53884',0x2a0d50c:'bl #0x2841818'},
  77701:{0x2a53910:'bl #0x25a46f8;mov x0, x19;bl #0x2a503a0;mov x0, x19;bl #0x2a504bc',0x2a53938:'bl #0x25b06b0',0x2a53958:'b #0x25f6ad4'},
  77675:{0x2a50420:'ldr x0, [x19, #0x1a8]',0x2a5047c:'bl #0x97a04d8;tbz w0, #0, #0x2a50498',0x2a50488:'mov x0, x20;mov x1, x19;mov x2, xzr;bl #0x2550c5c'},
  63063:{0x2550cc8:'bl #0x254fd88;tbz w0, #0, #0x2550ce0',0x2550d08:'ldr x3, [x8, #0x320];ldr x2, [x8, #0x328]',0x2550d18:'br x3'},
  63066:{0x2550ee4:'bl #0x2683d74',0x2551010:'bl #0x2a4ab20;tbz w0, #0, #0x2551020;ldrb w8, [x19, #0x49];cbz w8, #0x2551044',
         0x2551038:'ldr x9, [x8, #0x540];ldr x1, [x8, #0x548];blr x9;mov w1, #1;mov x0, x19;bl #0x2550158'},
  92463:{0x2ecd350:'ldr x0, [x19, #0x118];ldp x19, x30, [sp, #0x10];ldp x21, x20, [sp], #0x20;ret'},
  63104:{0x2552774:'ldr x9, [x8, #0x400];ldr x1, [x8, #0x408];blr x9;cbz x0, #0x2552974',0x2552814:'cmp w22, w0;b.ge #0x2552974',
         0x2552820:'bl #0x254f33c;cmp x0, #0;csel x21, x21, x0, eq;cbz x0, #0x255296c',0x25528bc:'mov x4, x0;mov x0, x21;mov x1, x23;mov x2, x24;mov x3, x19',
         0x25528e0:'bl #0x2671e50;cbz x0, #0x255296c;ldr x23, [x19, #0x78];mov x1, xzr;bl #0x25d9b68',0x255292c:'str w10, [x23, #0x18];str w24, [x8, #0x20]'},
  66550:{0x2671f0c:'bl #0x2a7d370;tbz w0, #0, #0x2671f58',0x2671f34:'bl #0x2671d30'},66549:{0x2671e04:'bl #0x266b034',0x2671e48:'b #0x25e9314'},
  65315:{0x25e9404:'bl #0x25e9abc;tbz w0, #0, #0x25e9654',0x25e9514:'bl #0x25ea074;tbz w0, #0, #0x25e95e4',
         0x25e95a0:'bl #0x25d9e68;cbz x0, #0x25e967c;ldrb w8, [x0, #0x24];cbz w8, #0x25e95b8;mov x0, x20;bl #0x25e14b4',
         0x25e9624:'bl #0x25db250;b #0x25e9658',0x25e9650:'bl #0x25ea604;mov x20, xzr;mov x0, x20'},
  66567:{0x2673338:'bl #0x266b034;cbz x0, #0x2673358',0x2673354:'b #0x25eeb90'},
  65341:{0x25eecf0:'tbz w0, #0, #0x25eedb8',0x25eed70:'bl #0x7af6340;mov x21, x0;cbz x0, #0x25eec84',
         0x25eed80:'bl #0x25d98c8;cbz x0, #0x25eee6c;mov x1, x20;mov x2, xzr;bl #0x8b8f5a4;tbz w0, #0, #0x25eec84;mov x0, x21;bl #0x25db1d8;tbz w0, #0, #0x25eec84',
         0x25eeda8:'mov w24, #1;mov w25, #5',0x25eedbc:'mov w24, wzr;mov w25, #6',0x25eee40:'cmp w25, #5;cset w8, eq;and w0, w8, w24'},
}


def collect():
    r=resources();v=Native();slots=[virtual(v,tid,s,mid) for tid,s,mid in ((11394,30,76533),(11394,32,76477),(13259,30,63066),(13259,44,92463),(13259,64,63104))]
    return dict(config=r,frozen_native_sha256=SHA(v.data),frozen_metadata_sha256=v.meta.sha256,slots=slots,method_windows=check_sequences(v,WINDOWS),
                limits=['2.7.91 common ability PPtr and inline mark verified; PassiveBuffAbility is a structural candidate, external MonoScript class not resolved.',
                        'Base non-hotfix Enemy.OnBorn before MoveController.OnStart is a relative call order, not a CV-4 game frame.',
                        'Root BuffData definitions are public pinned config. Actual 2.7.91 DB load and final applied stats not verified.'])


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);g=p.add_mutually_exclusive_group(required=True);g.add_argument('--out',type=Path);g.add_argument('--compare',type=Path);a=p.parse_args();e=collect()
    raw=(json.dumps(e,ensure_ascii=False,indent=2)+'\n').encode()
    if a.out:
        with a.out.open('xb') as f:f.write(raw)
    else:need(a.compare.read_bytes()==raw,'CV buff data evidence changed')
    print(f"PASS: two root BuffData rows, four actual common ability pointers, {len(e['slots'])} slots, {len(e['method_windows'])} frozen method windows")
