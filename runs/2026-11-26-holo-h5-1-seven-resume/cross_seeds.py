"""Retain viable opening combat seeds and resample the independent fear-navigation stream."""
from rolling import *
from pinned_inputs import warm
from tools.run_caster_seeds import trial_seeds
import os

cache=OrderedDict()
def play(job):
    i,root,combat,nav=job
    key=root,combat
    if key not in cache:
        q=load(root);q.update(battle_random_seed=combat,map_random_seed=nav);cp=Checkpoint(q,3100)
        assert not hasattr(cp.prefix,'wolf_map_random')
        if len(cache)>=6:cache.popitem(last=False)
        cache[key]=q,cp
    q,cp=cache[key];v=dict(q,map_random_seed=nav)
    if cp.playable:
        b=cp.node(v['actions']);b.request['map_random_seed']=nav;d=b.run()
    else:
        b=cp.prefix;d=cp.prefix_report
    es=d['events'];dead={e['target'] for e in es if e['kind']=='enemy_killed'}
    leak=next(((e['target'],round(e['hp'])) for e in es if e['kind']=='enemy_escaped'),('',0))
    rec=dict(i=i,root=root,battle=combat,map=nav,k=d['kills'],f=d['through_frame'],stop=d['stop'],h=round(sum(v.hp for v in b.live.values())/2**32)+leak[1],
             loss=leak,air=sum(k.startswith('w0-f12-') for k in dead),gun=sum(f'w0-f11-a{n}-n0' in dead for n in (6,7)),gr=sum(f'w0-f13-a{n}-n0' in dead for n in range(5)))
    target='w0-f13-a1-n0'
    rec['runner']=0 if target in dead else round(b.enemies[target].hp/2**32) if target in b.enemies else 18000
    return rec,v

if __name__=='__main__':
    w,tag,num=map(int,sys.argv[1:4]);roots=sys.argv[4:];r=random.Random(tag)
    by_combat={}
    all_known=os.environ.get('ARK_SEVEN_WIDE_SEEDS')=='1'
    batches=(271248,271254,271262,271272,271285,271297,271304,271316) if all_known else (271248,271254,271262,271272)
    for batch in batches:
        for s in (here/f'pairs-{batch}.jsonl').read_bytes().splitlines():
            if not s.endswith(b'}'):continue
            v=json.loads(s);b=v['battle'];score=(v['k'],v['f'])
            if b not in by_combat or score>by_combat[b][0]:by_combat[b]=(score,v['map'])
    combat=list(dict.fromkeys([load(n)['battle_random_seed'] for n in roots]+[b for b in sorted(by_combat,key=by_combat.get,reverse=True)]))[:48 if all_known else 16]
    fresh=[m for _,m in trial_seeds(num,tag)]
    jobs=[]
    for b in combat:
        maps=list(dict.fromkeys([by_combat[b][1]] if b in by_combat else []))
        if all_known:
            maps.extend(m for m in (53250712,34662656) if m not in maps)
        maps.extend(m for m in fresh if m not in maps)
        for k in maps:
            for n in roots:jobs.append((len(jobs),n,b,k))
    best={}
    with ProcessPoolExecutor(w,initializer=warm) as pool,(here/f'cross-seeds-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as log:
        for v,q in pool.map(play,jobs,chunksize=4):
            print(json.dumps(v),file=log)
            key=v['root'],v['battle'];scores=((v['k'],v['f'],-v['h']),(-v['h'],v['k']), (v['gun']+v['air'],v['k'],-v['h']),(-v['runner']-.12*v['h'],v['k']))
            if v['stop']=='stage_victory_projected' or any(x>best.get((key,j),()) for j,x in enumerate(scores)):
                (here/f'cross-seeds-{tag}-{v["i"]}-request.json').write_text(json.dumps(q,indent=2),encoding='utf8')
                for j,x in enumerate(scores):best[key,j]=max(x,best.get((key,j),()))
