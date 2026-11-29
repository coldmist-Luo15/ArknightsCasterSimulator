"""Reuse the safe opening beam tile instead of spending a redeployment on a second firing line."""
from aphris_keep_south import root0,root1,opening
from rolling import *
from experiment_rows import run_rows
cache=OrderedDict()

def arrange(q,p):
    root,cycle,cut,st,sface,mid,late,second,route,e2=p
    v=opening(q,root);moves=[]
    for a in v['actions']:
        f,u,k=a['frame'],a['operator_id'],a.get('kind','deploy')
        if u==A and f>=3054:continue
        if u==L and f==5754:a=out(5440,L)
        if u==S and f==5448:a=put(f,S,'F7',sface)
        if u==S and f==5736:a=cast(st,S)
        if u==S and f==8637:a=cast(st+2880,S)
        if u==E and f==8473:a=put(e2,E,'C6','l')
        if u==E and f>=8708 and k=='skill':continue
        moves.append(a)
    moves.extend(cast(f,E) for f in range(e2+240,e2+460,10))
    return plan(dict(v,actions=moves))

def controls(b,p):
    root,cycle,cut,st,sface,mid,late,second,route,e2=p
    start=[(cycle,cut),(mid,late),(second,12000)]
    marker=set();extra=[];old=b.hostile.coroutines
    def add(a):
        b.actions[a['frame']].append(a);extra.append(a)
    def tick():
        old();f=b.frame
        if f<3055 or f%4:return
        a=b.operators.get(A)
        if not a:return
        h=a.handler;c=h.field.card
        if f<=3085:
            if h.mode=='magazine' and 'opening' not in marker:add(cast(f,A));marker.add('opening')
            return
        for i,(begin,end) in enumerate(start):
            if f==end-end%4 and h.mode=='magazine':add(cast(f,A));return
            if not begin<=f<end or i in marker:continue
            if ready(a,f):
                add(cast(f,A));marker.add(i);return
        if f>=4000 and (f<cut or mid<=f<late) and h.mode=='magazine':
            phase=0 if f<cut else 1
            if ('turn',phase) not in marker and c.ready and b.dp>=c.cost:
                add(relay(f,f'turn{phase}','F6','d'));marker.add(('turn',phase));return
            if route and ('turn',phase) in marker and ('extra',phase) not in marker and c.ready and b.dp>=c.cost:
                dest='D6' if phase==0 or route=='d' else 'C6'
                if tuple(pos(dest).values()) not in b.occupied():
                    add(relay(f,f'curve{phase}',dest,'r'));marker.add(('extra',phase))
        if f>=e2-16:
            for key,item in tuple(c.active.items()):
                if (item['row'],item['col'])==(2,5):add(dict(frame=f,operator_id=A,kind='relay_withdraw',relay=key))
    b.hostile.coroutines=tick
    return extra

def sim(job):
    i,p,a,b=job;key=(a,b,bool(i))
    if key not in cache:
        q=load('nov27-bait-clear-tail');q.update(battle_random_seed=a,map_random_seed=b)
        if i:q=plan(q,squad={B:{'operator_id':A,'skill':3,'module':'Y'}})
        if len(cache)>=3:cache.popitem(last=False)
        cache[key]=q,Checkpoint(q,1650)
    q,cp=cache[key];v=arrange(q,p) if i else q;ops=[]
    if cp.playable:
        bd=cp.node(v['actions'])
        if i:ops=controls(bd,p)
        d=bd.run()
    else:d=cp.prefix_report
    if i and d['stop']=='stage_victory_projected':
        (here/f'aphris-stays-{i}-{a}-{b}-request.json').write_text(json.dumps(plan(v,add=ops),indent=2),encoding='utf8')
    es=d['events'];dead={e['target']:e['frame'] for e in es if e['kind']=='enemy_killed'}
    return dict(i=i,params=p,battle=a,map=b,k=d['kills'],f=d['through_frame'],stop=d['stop'],drop=dead.get('w0-f4-a0-n0'),
                mid=dead.get('w0-f9-a1-n0'),south=dead.get('w0-f11-a6-n0'),shots=sum(x['kind']=='beam_impact' and x['frame']>7000 for x in es),
                late=[(x['frame'],x['kind']) for x in es if x.get('operator_id')==A and x['kind'] in ('restore_default_mode','relay_deploy','discard_ammo') and x['frame']>=3040])

if __name__=='__main__':
    w,tag=map(int,sys.argv[1:]);r=random.Random(tag);opts=[()]
    for first in (3800,4030,4220,4420):
        for mid in (7230,7660,7990):
            for route in ('d','c',None):
                opts.append((root0,first,first+1450,5736,'r',mid,8820,9510,route,8473))
    while len(opts)<65:
        first=r.choice((3800,3970,4150,4330));st=r.choice((5670,5736,5860))
        opts.append((r.choice((root0,root1)),first,first+r.choice((950,1200,1350,1530)),st,r.choice('rrdl'),r.choice((7330,7500,7660,7920,8130)),
                     r.choice((8740,8890,9050,9260)),r.choice((9400,9630,9870)),r.choice(('d','c',None)),r.choice((8240,8390,8473,8580))))
    rows=[json.loads(l) for l in (here/'aphris-turn-271398.jsonl').read_bytes().splitlines() if l.endswith(b'}')]
    seeds=list(dict.fromkeys([(x['battle'],x['map']) for x in rows if x['i'] in (13,21) and x['drop']]))
    run_rows(here/f'aphris-stays-{tag}.jsonl',sim,[(i,p,a,b) for a,b in seeds for i,p in enumerate(opts)],w)
