"""Field-level bridge for the actual event shooter's projectile, not runtime equivalence."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

TOOLS=Path(__file__).resolve().parent;sys.path.insert(0,str(TOOLS))
from verify_projectile_gates import Bundle, CompressionHelper, CompressionFlags, ROOT, RUN, decompress_lz4ak, require, verified_entry
from verify_egun_attack import load_bundle


def collect():
    CompressionHelper.DECOMPRESSION_MAP[CompressionFlags.LZHAM]=decompress_lz4ak
    name='battle/prefabs/[uc]projectiles.ab';folder=ROOT/'runs/2026-11-17-H9-6-independent/official-assets'
    catalog=(folder/'hot_update_list.json').read_bytes();h=hashlib.sha256(catalog).hexdigest();ver=json.loads((folder/'version.json').read_bytes())
    require(h=='fbcc848ed5900ee3e486d68e12d2ee788f37eb02f4e4af23a800afc71e163868' and ver['clientVersion']=='2.7.91','Catalog mismatch')
    idx={r['name']:r for r in json.loads(catalog)['abInfos']};base=Bundle(verified_entry(RUN/'base-apk','assets/AB/Android/'+name));cur=load_bundle('official-projectiles',name,idx,ver,h)
    enemies=load_bundle('official-enemies-14','battle/enm_pfb_14.ab',idx,ver,h);source={}
    for uid in ('enemy_1356_egun','enemy_1356_egun_2'):
        _,root=enemies.component('dyn/battle/prefabs/enemies/'+uid+'.prefab','_modes');p,=root['_modes'];mode=enemies.tree(p);atk=enemies.tree(mode['_attack'])
        require(atk['m_Enabled']==1 and mode['_attack']==mode['_combat'] and atk['_projectileKey']=='projectile_enemy_egun','Enemy attack key')
        source[uid]=dict(mode=p,ability=mode['_attack'],projectile_key=atk['_projectileKey'])
    path='dyn/battle/prefabs/[uc]projectiles/projectile_enemy_egun.prefab';parts={}
    for category,key,added in [('movement','_rotateToTarget','_speedKey'),('projectile','_stopWhenSourceInvalid','_randomDelayToBornKey')]:
        i,a=base.component(path,key);j,b=cur.component(path,key)
        require(i==j and a['m_Enabled']==1 and list(a)==[k for k in b if k!=added], 'Component identity/layout')
        require(set(b)-set(a)=={added} and b[added]=='' and all(a[k]==b[k] for k in a),'Unexpected version difference')
        sid=base.objects[i].serialized_type.script_id.hex();require(sid==cur.objects[j].serialized_type.script_id.hex(),'Serialized script ID')
        parts[category]=dict(component=i,serialized_script_id=sid,common_fields=a,only_in_2_7_91={added:b[added]})
    mover=parts['movement']['common_fields'];_,cross=base.component(path.replace('enemy_egun','crossbow'),'_rotateToTarget')
    keys=[k for k in mover if k.startswith('_')];require(len(keys)==48 and keys==[k for k in cross if k.startswith('_')] and all(mover[k]==cross[k] for k in keys) and mover['m_Script']==cross['m_Script'],'Frozen profiles differ')
    entries=(RUN/'base-apk/entries.json').read_bytes();paths=[r['path'] for r in json.loads(entries)];require(len(paths)==len(set(paths))==3852,'Frozen APK entry list')
    enemy_bundles=[p for p in paths if '/enm_pfb_' in p or '/enm_art_' in p];require(not any(p.endswith(('/enm_pfb_14.ab','/enm_art_14.ab')) for p in paths),'Recheck frozen enemy assets')
    return dict(scope='Only the ordinary named prefab and two components. No version transfer of code, timing, other bundles, or a combat result.',
                base_bundle_sha256=base.sha,official_bundle_sha256=cur.sha,official_catalog_sha256=h,version=ver,official_enemy_bundle_sha256=enemies.sha,official_source_attacks=source,
                base_root=base.env.container[path].path_id,official_root=cur.env.container[path].path_id,parts=parts,base_crossbow_matching_movement_fields=len(keys),base_entries_sha256=hashlib.sha256(entries).hexdigest(),base_enemy_bundles_listed=enemy_bundles,
                verified_2_7_91_move_logic_frame=None,runtime_equivalence_verified=False)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);g=p.add_mutually_exclusive_group(required=True);g.add_argument('--out',type=Path);g.add_argument('--compare',type=Path);a=p.parse_args()
    data=(json.dumps(collect(),indent=2)+'\n').encode()
    if a.out:
        with a.out.open('xb') as f:f.write(data)
    else:require(a.compare.read_bytes()==data,'Saved bridge differs')
    print('PASS: two official shooters bound; 48 frozen movement fields match; two added fields in the current components')
