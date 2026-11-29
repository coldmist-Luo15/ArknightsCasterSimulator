"""Read-only static checks for projectile lifecycle evidence from the frozen CN 78.0 APK.

No emulation, imported code from bundles, game process, or video. The checks
pin resource pointers, method slots and selected branch operands, not a battle.
"""
import hashlib
import json
from pathlib import Path
import struct
import sys

import capstone
import UnityPy
from UnityPy.enums import CompressionFlags
from UnityPy.helpers import CompressionHelper

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parent
sys.path.insert(0, str(TOOLS))
from disassemble_battle import Elf
from index_metadata import MetadataIndex
from native_code_view import read_code
from vendor.lz4ak import decompress_lz4ak

RUN = ROOT/'runs/2026-11-18-projectiles'
NATIVE = ROOT/'runs/2026-11-17-H9-6-independent/apk-native'
OLD = ROOT/'runs/2026-10-30-H9-6/apk-config'


def require(ok, message):
    if not ok:
        raise ValueError(message)


def verified_entry(folder, name):
    manifest = json.loads((folder/'manifest.json').read_bytes())
    ref = json.loads((NATIVE/'manifest.json').read_bytes())
    require(all(manifest[k] == ref[k] for k in ('resolved_url', 'package_bytes', 'etag')), 'APK identity mismatch')
    row, = (r for r in manifest['extracted'] if r['path'] == name)
    raw = (folder/'extracted'/name).read_bytes()
    require(row['crc32_verified'] and len(raw) == row['bytes'] and hashlib.sha256(raw).hexdigest() == row['sha256'], name)
    return raw


class Bundle:
    def __init__(self, raw):
        self.env = UnityPy.load(raw)
        self.objects = {o.path_id: o for o in self.env.objects}
        self.sha = hashlib.sha256(raw).hexdigest()

    def tree(self, pointer):
        require(pointer['m_FileID'] == 0, 'Unresolved external reference')
        return self.objects[pointer['m_PathID']].read_typetree()

    def component(self, path, field):
        obj = self.env.container[path]
        root = obj.read_typetree()
        rows = []
        for entry in root['m_Component']:
            ptr = entry['component']
            tree = self.tree(ptr)
            if field in tree:
                require(tree['m_GameObject'] == {'m_FileID': 0, 'm_PathID': obj.path_id}, 'Wrong component owner')
                rows.append((ptr['m_PathID'], tree))
        selected, = rows
        return selected


def bound_attacks():
    CompressionHelper.DECOMPRESSION_MAP[CompressionFlags.LZHAM] = decompress_lz4ak
    prefix = 'assets/AB/Android/'
    bundles = [(RUN/'base-apk', 'charpack/char_180_amgoat.ab'), (OLD, 'battle/enm_pfb_base_0.ab'),
               (RUN/'base-apk', 'battle/prefabs/[uc]projectiles.ab')]
    character, enemies, shots = [Bundle(verified_entry(folder, prefix+name)) for folder, name in bundles]
    rows = []
    for bundle, key, base in [(character, 'char_180_amgoat', 'characters'), (enemies, 'enemy_1003_ncbow', 'enemies')]:
        root_id, root = bundle.component('dyn/battle/prefabs/'+base+'/'+key+'.prefab', '_modes')
        for ptr in root['_modes']:
            mode = bundle.tree(ptr); atk = bundle.tree(mode['_attack']); pk = atk['_projectileKey']
            entry = {'owner': key, 'root_component': str(root_id), 'mode': bundle.tree(mode['m_GameObject'])['m_Name'],
                     'attack_component': str(mode['_attack']['m_PathID']), 'projectile_key': pk,
                     'attack': {k: atk[k] for k in ('_waitForAttackEvent','_waitForProjectileInvalid','_notClearProjectileWhenCastEnd')},
                     'variants': {}}
            for suffix in ('', '_logic'):
                pid, shot = shots.component('dyn/battle/prefabs/[uc]projectiles/'+pk+suffix+'.prefab', '_stopWhenSourceInvalid')
                entry['variants'][pk+suffix] = {'component': str(pid), **{k: shot[k] for k in (
                    '_managedBySource','_stopWhenSourceInvalid','_alwaysHitTraceTargetInTheEnd',
                    '_alwaysHitTraceTargetWhenReached','_alwaysReachInTheEnd')}}
            rows.append(entry)
    require([r['projectile_key'] for r in rows] == ['projectile_amgoat','projectile_amgoat_s3','projectile_crossbow'], 'Unexpected modes')
    return rows, {name:b.sha for (_, name), b in zip(bundles,(character,enemies,shots))}


def static_branches():
    elf = Elf(verified_entry(NATIVE, 'lib/arm64-v8a/libil2cpp.so'))
    meta = MetadataIndex(verified_entry(NATIVE, 'assets/bin/Data/Managed/Metadata/global-metadata.dat'))
    checks = [('Projectile', 'OnProjectileStop', 53), ('RangedAttack', 'ClearProjectile', 67),
              ('SimpleProjectile', 'get_stopWhenSourceInvalid', 42), ('Projectile', 'ExtraCheckToFinish', 46),
              ('SimpleProjectile', 'get_alwaysHitTraceTargetInTheEnd', 43), ('SimpleProjectile', 'get_alwaysReachInTheEnd', 45)]
    slots = {}
    for typ, name, slot in checks:
        row, = [m for m in meta.methods if m['name'] == name and meta.types[m['type_id']]['name'] == typ
                and meta.types[m['type_id']]['namespace'].startswith('Torappu.Battle')]
        require(struct.unpack_from('<H', meta.data, row['offset']+28)[0] == slot, name)
        slots[typ+'.'+name] = slot
    # Check the actual instructions in source bytes, not the saved textual listings.
    needles = {
        0x2e5284c:'ldrb w8, [x19, #0x22c]', 0x2e52850:'cbz w8, #0x2e52888',
        0x2e52854:'ldrb w8, [x19, #0x22d]', 0x2e52858:'cbnz w8, #0x2e52888',
        0x2e5287c:'ldr x9, [x8, #0x570]', 0x2e52884:'blr x9', 0x2e57130:'bl #0x284a650',
        0x284a6b4:'b #0x2848210', 0x284b540:'ldr x9, [x8, #0x3e0]', 0x284b54c:'tbz w0, #0, #0x284b5a8',
        0x284b558:'ldp x0, x1, [x20, #0xf8]', 0x284b564:'tbnz w0, #0, #0x284b5a8',
        0x284b580:'ldr x9, [x8, #0x420]', 0x284b58c:'tbz w0, #0, #0x284b5a8', 0x284b5a4:'b #0x2848210',
        0x284826c:'cbz w8, #0x284827c', 0x2848280:'strb w8, [x19, #0xa4]', 0x28482a4:'ldr x9, [x8, #0x490]',
        0x2847e48:'ldrb w8, [x19, #0xa5]', 0x2847e50:'cbnz w8, #0x2847eb4',
        0x2847e6c:'ldr x9, [x8, #0x3f0]', 0x2847e78:'tbz w0, #0, #0x2847e84', 0x2847e80:'bl #0x2858ffc',
        0x2847e9c:'ldr x9, [x8, #0x410]', 0x2847ea8:'tbz w0, #0, #0x2847eb4', 0x2847eb0:'bl #0x28590b4',
        0x2859064:'cbnz w8, #0x28590a8', 0x285907c:'tbz w0, #0, #0x28590a8', 0x2859088:'strb w8, [x19, #0xa7]',
        0x285909c:'mov w2, #1', 0x28590a4:'b #0x2848fc4', 0x284bb0c:'bl #0x2849788',
        0x284bb54:'tbz w0, #0, #0x284bb74', 0x284bb70:'bl #0x267ceb0', 0x284bb88:'bl #0x284986c',
    }
    dis = capstone.Cs(capstone.CS_ARCH_ARM64, capstone.CS_MODE_ARM)
    for addr, expected in needles.items():
        raw, _ = read_code(elf, addr, 4)
        ins, = dis.disasm(raw, addr)
        require(ins.mnemonic+' '+ins.op_str == expected, f'Static instruction mismatch: {addr:x}')
    return slots, {hex(k):v for k,v in needles.items()}


if __name__ == '__main__':
    attacks, bundles = bound_attacks()
    slots, instructions = static_branches()
    print(json.dumps({'scope':'CN 78.0 static base path; no game or native instructions executed',
                      'bundles':bundles, 'attacks':attacks, 'slots':slots, 'instructions':instructions}, indent=2))
