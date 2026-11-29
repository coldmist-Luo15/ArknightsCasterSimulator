"""Get Logos S2 ready before the F9301 spell by withdrawing his first deployment sooner."""
from rolling import *
from pinned_inputs import warm

cache=OrderedDict()
def play(job):
    i,root,ret,site,face0,landing,lag,off=job
    key=root,ret
    if key not in cache:
        q=load(root)
        if ret:q=plan(q,add=[out(ret,L)])
        q['actions']=[a for a in q['actions'] if not(a['operator_id']==L and a['frame']>8900)]
        if len(cache)>=3:cache.popitem(last=False)
        cache[key]=q,Checkpoint(q,8940)
    q,cp=cache[key]
    b=cp.node(q['actions']);clock=b.hostile.coroutines;extra=[];landed=None;first=None;press=None
    def add(a):extra.append(a);b.actions[a['frame']].append(a)
    def tick():
        nonlocal landed,first,press
        clock();f=b.frame
        if f<landing:return
        if landed is None:
            if f<b.ready_at[L] or tuple(pos(site).values()) in b.occupied():return
            if b.dp<int(b.cards[L]['panel_attributes']['cost']*(1+.5*min(2,b.paid_count[L]))):return
            add(put(f,L,site,face0));landed=f;return
        a=b.operators.get(L)
        if not a:return
        if press is None and ready(a,f):
            if first is None:first=f
            if f>=first+lag:
                add(cast(f,L));press=f
        if off and f==off:add(out(f,L))
    b.hostile.coroutines=tick;d=b.run();es=d['events']
    leak=next(((e['target'],round(e['hp'])) for e in es if e['kind']=='enemy_escaped'),('',0))
    dead={e['target'] for e in es if e['kind']=='enemy_killed'}
    scores=[round(sum(e.get('damage',0) for e in es if e.get('operator_id')==L and e.get('target')==f'w0-f13-a{n}-n0')) for n in (1,4)]
    rec=dict(i=i,root=root,k=d['kills'],f=d['through_frame'],stop=d['stop'],unresolved=d['combat_unresolved'],life=d['remaining_life'],
             h=round(sum(e.hp for e in b.live.values())/2**32)+leak[1],loss=leak,ret=ret,land=landed,skill=press,off=off,site=site,face=face0,dmg=scores,
             gun=sum(f'w0-f11-a{n}-n0' in dead for n in (6,7)),air=sum(e.startswith('w0-f12-') for e in dead))
    return rec,plan(q,add=extra)
if __name__=='__main__':
    w,tag=map(int,sys.argv[1:3]);roots=sys.argv[3:];r=random.Random(tag);best={};jobs=[]
    for ret in (5360,5384,5400,5426,5330,5280,0):
        for root in roots:
            for j in range(90):
                site=r.choices(('E5','C6','F7','F5'),weights=(11,5,2,1))[0]
                land=r.choices((9020,9048,9056,9068,9080,9092,9107,9135,9180,9252,9360,9480,9650,10050),weights=(5,5,4,3,3,3,3,1,1,1,1,1,1,1))[0]
                lag=r.choices((0,2,7,16,32,55,90),weights=(10,2,2,2,1,1,1))[0]
                off=r.choices((0,9363,9367,9369,9370,9371,9374,9450),weights=(13,1,1,2,4,1,1,1))[0]
                jobs.append((len(jobs),root,ret,site,r.choice('llllrrud'),land,lag,off))
    with ProcessPoolExecutor(w,initializer=warm) as pool,(here/f'earlier-lock-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as log:
        for v,q in pool.map(play,jobs,chunksize=5):
            print(json.dumps(v),file=log)
            key=v['root'],v['site'],v['k'],v['gun'],v['air']
            ranks=((-v['h'],v['f']),(v['f'],-v['h']),(sum(v['dmg'])-v['h']/4,v['k']))
            if v['stop']=='stage_victory_projected' or any(s>best.get((key,j),()) for j,s in enumerate(ranks)):
                (here/f'earlier-lock-{tag}-{v["i"]}-request.json').write_text(json.dumps(q,indent=2),encoding='utf8')
                for j,s in enumerate(ranks):best[key,j]=max(s,best.get((key,j),()))
