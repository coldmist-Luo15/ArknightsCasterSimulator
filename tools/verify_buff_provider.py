"""Identify the receiver of the frozen BuffData lookup by a *second call site*.

No method-spec decoding, runtime registration, or inference from the BuffDB name.
The receiver is bound; the payload, population time and effective rows are not.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from verify_crossbow_family import check_sequences
from verify_crossbow_hit import Native, need

SAME_RECEIVER = 'adrp x8, #0xc6d7000;ldr x8, [x8, #0x468];ldr x0, [x8];bl #0x7f13878'
TEMPLATE_RECEIVER = 'adrp x8, #0xc6b7000;ldr x8, [x8, #0x870];ldr x0, [x8];bl #0x7f13878'
WINDOWS = {
    78277:{0x2a7d3e0:'ldrb w8, [x20, #0x20];cbz w8, #0x2a7d3fc;ldr x0, [x20, #0x18];ldr x2, [x20, #0xc0];mov x1, x19;bl #0x2a7cfe8;b #0x2a7d454',
           0x2a7d3fc:'ldr x0, [x20, #0x30];add x1, sp, #0x18;bl #0x2a7d208'},
    78276:{0x2a7d068:'bl #0x2a7d138',0x2a7d080:'bl #0x2a7d208',0x2a7d098:'bl #0x41f6dcc',0x2a7d0f4:'bl #0x41f3ab0'},
    78278:{0x2a7d1ac:SAME_RECEIVER+';cbz x0, #0x2a7d204',0x2a7d1c8:'mov x21, x0',
           0x2a7d1dc:'ldr x8, [x21];mov x0, x21;mov x1, x20;mov x2, x19;ldr x4, [x8, #0x250];ldr x3, [x8, #0x258]',0x2a7d200:'br x4'},
    78280:{0x2a7d668:SAME_RECEIVER+';cbz x0, #0x2a7d6ec;mov x1, x19;mov x2, x20;bl #0x2a7d6f0'},
    78281:{0x2a7d4f8:TEMPLATE_RECEIVER,0x2a7d538:'ldr x9, [x8, #0x250];ldr x3, [x8, #0x258];blr x9',0x2a7d550:'bl #0x2a6f0dc'},
    78279:{0x2a7d334:'bl #0x959d184;tbz w0, #0, #0x2a7d354',0x2a7d350:'b #0x2a7d5dc',0x2a7d368:'b #0x2a7d470'},
}


def collect():
    v=Native(); windows=check_sequences(v,WINDOWS)
    need(v.rows[78457]==(0x2a7d6f0,'BuffDB.TryGetTemplate') and v.rows[78278]==(0x2a7d138,'BuffDBUtil.TryGetBuffData'),'Receiver anchor')
    return dict(scope='Frozen CN 78.0 base, no hotfix. Identity of receiver only, not the 2.7.91 database rows.',
                lib_sha256=hashlib.sha256(v.data).hexdigest(),metadata_sha256=v.meta.sha256,normalized_metadata_sha256=hashlib.sha256(v.meta.data).hexdigest(),
                data_receiver_usage='0xc6d7468',corroborating_nonvirtual_call='BuffDB.TryGetTemplate',
                data_lookup_vtable_offset='0x250',other_template_provider_usage='0xc6b7870',
                direct_calls_checked={'0x2a7d6f0':v.rows[78457][1],'0x2a7d138':v.rows[78278][1]},windows=windows,
                data_registration_site=None,loaded_asset_path=None,energy_buff_definition=None,overload_buff_definition=None)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);g=p.add_mutually_exclusive_group(required=True)
    g.add_argument('--out',type=Path);g.add_argument('--compare',type=Path);a=p.parse_args();e=collect()
    raw=(json.dumps(e,ensure_ascii=False,indent=2)+'\n').encode()
    if a.out:
        with a.out.open('xb') as f:f.write(raw)
    else:need(a.compare.read_bytes()==raw,'Buff provider evidence changed')
    print(f"PASS: {len(e['windows'])} checked windows; same receiver for BuffData virtual lookup and direct BuffDB.TryGetTemplate; other template provider differs")
