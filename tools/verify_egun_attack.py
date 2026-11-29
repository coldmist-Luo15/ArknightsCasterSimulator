"""Offline resource evidence for both 2.7.91 gang shooters. Does not run Spine or APK code.

A bounded, sample-specific reader walks the 3.8.99 animation timelines, starting
from the unique event-table/animation-table boundary, not by searching for a
plausible time float. This is not a general skeleton or game clock reader.
"""
import hashlib
import json
import math
from pathlib import Path
import struct
import sys

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
from verify_projectile_gates import Bundle, CompressionFlags, CompressionHelper, decompress_lz4ak, require, ROOT, RUN


class Reader:
    def __init__(self, data):
        self.data, self.pos = data, 0

    def take(self, n):
        end = self.pos+n
        require(0 <= n and end <= len(self.data), 'Truncated timeline')
        raw = self.data[self.pos:end]; self.pos = end
        return raw

    def uint(self):
        result = 0
        for shift in range(0, 35, 7):
            b = self.take(1)[0]; result |= (b & 127) << shift
            if b < 128:
                return result
        raise ValueError('Invalid variable-length integer')

    def string(self):
        size = self.uint()
        return self.take(size-1).decode('utf-8') if size else None

    def time(self):
        t, = struct.unpack('>f', self.take(4)); require(math.isfinite(t) and t >= 0, 'Invalid key time')
        return t

    def curve(self):
        kind = self.take(1)[0]; require(kind in (0, 1, 2), 'Unknown interpolation')
        if kind == 2: self.take(16)


def clip(r, *, attachment_resets=()):
    duration, events = 0., []
    def series(count, value, curved=True, attachment=False):
        nonlocal duration
        previous = -1.
        for i in range(count):
            offset = r.pos
            time = r.time()
            require(time >= previous or (attachment and (offset, previous, time) in attachment_resets),
                    f'Unordered timeline at byte {offset}: {previous} -> {time}')
            previous = time
            duration = max(duration,time); value()
            if curved and i+1 < count: r.curve()
    for group in ('slot','bone'):
        for _ in range(r.uint()):
            r.uint()  # slot or bone index
            for _ in range(r.uint()):
                kind, count = r.take(1)[0], r.uint()
                if group == 'slot' and kind == 0: series(count, r.uint, False, attachment=True)
                else:
                    sizes = {1:4, 2:8} if group == 'slot' else {0:4, 1:8, 2:8, 3:8}
                    require(kind in sizes, 'Unknown timeline type'); series(count,lambda: r.take(sizes[kind]))
    for size in (11,16):  # IK, transform constraint payloads after frame time
        for _ in range(r.uint()):
            r.uint(); series(r.uint(),lambda: r.take(size))
    require(r.uint() == 0, 'Path constraints outside this sample')
    def deform():
        n = r.uint()
        if n: r.uint(); r.take(4*n)
    for _ in range(r.uint()):
        r.uint()
        for _ in range(r.uint()):
            r.uint()
            for _ in range(r.uint()):
                r.uint(); series(r.uint(),deform)
    def draw():
        for _ in range(r.uint()): r.uint(); r.uint()
    series(r.uint(),draw,False)
    for _ in range(r.uint()):
        offset = r.pos; t = r.time(); require(r.uint()==0, 'Unexpected event id')
        r.uint(); r.take(4)
        if r.take(1)[0]: r.string()
        duration=max(duration,t); events.append({'name':'OnAttack','seconds':t,'time_offset':offset})
    return {'duration_seconds':duration,'events':events}


def parse_skeleton(data):
    r = Reader(data); r.string(); require(r.string() == '3.8.99', 'Unexpected Spine version'); r.take(16)
    require(r.take(1) == b'\0', 'Unexpected optional header'); strings = [r.string() for _ in range(r.uint())]
    require(strings.count('OnAttack') == 1, 'Ambiguous event name'); idx = strings.index('OnAttack')+1
    # One event declaration, selected name ref, default int=0,float=0,string='',audio=null;
    # six clips, followed by the length-coded first clip name. Require unique boundary.
    marker = bytes([1,idx,0])+b'\0'*4+b'\x01\x00\x06\x07Attack'
    require(data.count(marker) == 1, 'Unknown/ambiguous event table layout');r.pos=data.index(marker)+len(marker)-7
    clips = {}
    for expected in ('Attack','Default','Die','Idle','Move','Skill'):
        require(r.string()==expected, 'Wrong animation boundary: '+expected)
        clips[expected] = clip(r)
    require(r.pos==len(data), 'Trailing skeleton bytes');return clips


def load_bundle(directory, name, catalog, version, catalog_hash):
    folder=RUN/directory; m=json.loads((folder/'manifest.json').read_bytes()); row,=m['files']
    require(m['version']==version and m['catalog_sha256']==catalog_hash and row['official_entry']==catalog[name], 'Resource version mismatch')
    raw=(folder/'extracted'/name).read_bytes(); require(len(raw)==catalog[name]['abSize'] and hashlib.md5(raw).hexdigest()==catalog[name]['md5'] and hashlib.sha256(raw).hexdigest()==row['sha256'], name)
    return Bundle(raw)


def direct_child(bundle, obj, name):
    transform, = [component for cp in obj['m_Component'] if 'm_Children' in (component := bundle.tree(cp['component']))]
    child, = [go for ptr in transform['m_Children'] if (go := bundle.tree(bundle.tree(ptr)['m_GameObject']))['m_Name'] == name]
    return child


def collect():
    directory=ROOT/'runs/2026-11-17-H9-6-independent/official-assets'; catalog_raw=(directory/'hot_update_list.json').read_bytes(); catalog_hash=hashlib.sha256(catalog_raw).hexdigest()
    version=json.loads((directory/'version.json').read_bytes()); catalog=json.loads(catalog_raw)
    require(catalog['versionId']==version['resVersion'] and version['clientVersion']=='2.7.91', 'Unexpected version')
    require(catalog_hash == 'fbcc848ed5900ee3e486d68e12d2ee788f37eb02f4e4af23a800afc71e163868', 'Unknown catalog')
    CompressionHelper.DECOMPRESSION_MAP[CompressionFlags.LZHAM]=decompress_lz4ak
    index={row['name']:row for row in catalog['abInfos']}
    enemy,arts,shots=[load_bundle(folder,name,index,version,catalog_hash) for folder,name in (
        ('official-enemies-14','battle/enm_pfb_14.ab'),('official-enemy-arts-14','refs/arts/enm_art_14.ab'),
        ('official-projectiles','battle/prefabs/[uc]projectiles.ab'))]
    entries=[]
    for uid in ('enemy_1356_egun','enemy_1356_egun_2'):
        _,root=enemy.component(f'dyn/battle/prefabs/enemies/{uid}.prefab','_modes');mp,=root['_modes'];mode=enemy.tree(mp)
        require(mode['_combat']==mode['_attack'], 'Distinct combat override'); atk=enemy.tree(mode['_attack']); an=enemy.tree(root['_animator'])
        bind,=[b for b in an['_animations'] if b['animKey']==atk['_animKey']];require(bind['animName']=='Attack','Missing attack binding')
        ptr=an['_skeleton']; skeleton=enemy.tree(ptr)['skeletonDataAsset'];file_id=skeleton['m_FileID'];externals=enemy.objects[ptr['m_PathID']].assets_file.externals
        require(0 < file_id <= len(externals),'Invalid external index');cab=externals[file_id-1].path.rsplit('/',1)[-1]
        asset=arts.objects[skeleton['m_PathID']];require(asset.assets_file.name==cab,'External CAB mismatch');td=asset.read_typetree(); key=td['skeletonJSON'];text=arts.tree(key); require(text['m_Name']==uid+'.skel','Wrong skeleton')
        data=text['m_Script'].encode('utf-8','surrogateescape');clips=parse_skeleton(data)
        skill_obj = direct_child(enemy, direct_child(enemy, enemy.tree(root['m_GameObject']), 'Skills'), 'AddEnergy')
        (skill_id, skill), = [(cp['component']['m_PathID'], d) for cp in skill_obj['m_Component'] if '_animKey' in (d:=enemy.tree(cp['component']))]
        skill_bind, = [b for b in an['_animations'] if b['animKey'] == skill['_animKey']]
        require(skill_bind['animName'] == 'Skill' and '_projectileKey' not in skill, 'Unexpected AddEnergy binding')
        pk=atk['_projectileKey']; pid,shot=shots.component('dyn/battle/prefabs/[uc]projectiles/'+pk+'.prefab','_stopWhenSourceInvalid')
        entries.append({'owner':uid, 'attack_component':str(mode['_attack']['m_PathID']), 'binding':bind,
                        'AddEnergy': {'component':str(skill_id), 'binding':skill_bind, 'wait_for_attack_event':skill['_waitForAttackEvent']},
                        'wait_for_attack_event':atk['_waitForAttackEvent'],'pre_delay_field':atk['_preDelay'],
                        'wait_for_projectile_invalid':atk['_waitForProjectileInvalid'],'keep_on_cast_end':atk['_notClearProjectileWhenCastEnd'],
                        'projectile_key':pk, 'projectile_component':str(pid), 'projectile_fields':{k:shot[k] for k in ('_stopWhenSourceInvalid','_alwaysHitTraceTargetInTheEnd','_managedBySource')},
                        'skeleton_cab':cab,'skeleton_data':str(asset.path_id),'skeleton_text_asset':str(key['m_PathID']),
                        'skeleton_sha256':hashlib.sha256(data).hexdigest(),'clips':clips,'verified_launch_logic_frame':None})
    return {'version':version,'enemies':entries,'scope':'Resource animation time only, not video time or a proven game-frame offset. No game code executed.'}


if __name__=='__main__':
    print(json.dumps(collect(),ensure_ascii=False,indent=2))
