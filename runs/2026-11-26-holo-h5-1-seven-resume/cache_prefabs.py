"""Store only verified, immutable prefab projections after a complete reference replay."""
import hashlib
import json
import marshal
from pathlib import Path
from study import here, tables, load, run_caster_stage

data = here / 'verified-prefabs-271339.marshal'
manifest = here / 'verified-prefabs-271339.json'

def sources(blobs):
    h=hashlib.sha256()
    for path in sorted((here.parents[1]/'arkengine').glob('*.py')):
        h.update(path.name.encode())
        h.update(path.read_bytes())
    return dict(code=h.hexdigest(),bundles={k:s['sha256'] for k,(_,s) in blobs.items()},
                table_index=tables.source['index_sha256'])

def hydrate(blobs):
    if not manifest.exists():return
    meta=json.loads(manifest.read_bytes())
    if meta['sources']!=sources(blobs):return
    raw=data.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=meta['sha256']:
        raise ValueError('Derived prefab cache checksum mismatch')
    tables._prefab_data.update(marshal.loads(raw))

if __name__=='__main__':
    from pinned_inputs import warm
    warm()
    name='nov27-clean-clear'
    d=json.loads(json.dumps(run_caster_stage(tables,load(name))))
    assert d==json.loads((here/(name+'-result.json')).read_bytes())
    before={}
    for key,item in tables._prefab_data.items():
        try:marshal.dumps((key,item))
        except ValueError:continue
        before[key]=item
    raw=marshal.dumps(before)
    keys=json.loads((here/'cache-input-list.json').read_bytes())['bundles']
    meta=dict(sources=sources({k:tables.verified_bundle(k) for k in keys}),sha256=hashlib.sha256(raw).hexdigest())
    data.write_bytes(raw)
    manifest.write_text(json.dumps(meta),encoding='utf8')
    print(len(before),len(raw),len(d['events']),flush=True)
