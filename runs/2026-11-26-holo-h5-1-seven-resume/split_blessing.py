"""Swap a pair of middle-wave posts to keep the first cannon from taking both jammer and blessing."""
from rolling import *
from pinned_inputs import warm
from itertools import combinations
cache={}
def play(job):
    i,root,pair,bhead,thead,shead,ld,fallback,stun=job
    if root not in cache:
        q=load(root);cache[root]=q,Checkpoint(q,5405)
    q,cp=cache[root];v=deepcopy(q);swap={pair[0]:pair[1],pair[1]:pair[0]};acts=[]
    origL=next((a for a in v['actions'] if a['operator_id']==L and a['frame']>8750 and 'row' in a),None)
    lpos=chr(65+origL['row'])+str(origL['col']+1) if origL else 'E5';lt=swap.get(lpos,lpos)
    first=origL['frame'] if origL else 9110
    for a in v['actions']:
        f,u,k=a['frame'],a['operator_id'],a.get('kind','put')
        if f>=5405:
            if u==L and f>8750:continue
            if u in (W,M) and k=='withdraw':continue
            if k=='put':
                cell=chr(65+a['row'])+str(a['col']+1)
                if cell in swap:a.update(pos(swap[cell]))
                if u in (S,B,T) and cell in swap:a['direction']=face[{S:shead,B:bhead,T:thead}[u]]
            if u==B and k=='skill' and 8350<f<8950 and stun:
                a['frame']+=stun
        acts.append(a)
    v['actions']=sorted(acts,key=lambda a:a['frame']);b=cp.node(v['actions']);clock=b.hostile.coroutines;extra=[];lplaced=None;lbutton=False;last={};state={}
    def add(a):extra.append(a);b.actions[a['frame']].append(a)
    def tick():
        nonlocal lplaced,lbutton
        clock();f=b.frame
        if f%3:return
        if f>=first and not lplaced and L not in b.operators and f>=b.ready_at[L] and b.dp>=int(b.cards[L]['panel_attributes']['cost']*(1+.5*min(2,b.paid_count[L]))):
            loc=lt
            if tuple(pos(loc).values()) in b.occupied():
                if fallback and f>=first+30:loc=next((t for t in ('F7','E5','C6','D9','E9','F5','F11') if tuple(pos(t).values()) not in b.occupied()),None)
                else:loc=None
            if loc:add(put(f,L,loc,ld));lplaced=f
        for u,a in tuple(b.operators.items()):
            if u in (S,W,M):state[u]=f
            if u not in b.cards or f-last.get(u,-999)<110 or f<9800 and u!=L or not ready(a,f):continue
            if any(x['operator_id']==u and x.get('kind')=='skill' and f<=x['frame']<f+220 for x in v['actions']):continue
            add(cast(f,u));last[u]=f
            if u==L and not lbutton:
                lbutton=True
                if fallback==1:add(out(f+40,L))
    b.hostile.coroutines=tick;d=b.run();ev=d['events'];dead={e['target'] for e in ev if e['kind']=='enemy_killed'};lost=next(((e['target'],round(e['hp'])) for e in ev if e['kind']=='enemy_escaped'),('',0))
    z=dict(i=i,root=root,pair=pair,k=d['kills'],f=d['through_frame'],stop=d['stop'],h=round(sum(e.hp for e in b.live.values())/2**32)+lost[1],loss=lost,
          gun=sum(f'w0-f11-a{n}-n0' in dead for n in (6,7)),air=sum(k.startswith('w0-f12-') for k in dead),gr=sum(f'w0-f13-a{n}-n0' in dead for n in range(5)),
          snow=state.get(S),wolf=state.get(W),bless=next((e['frame'] for e in ev if e['kind']=='blessing_consumed' and e['frame']>5405),None))
    return z,plan(v,add=extra)
if __name__=='__main__':
    n,w,tag=map(int,sys.argv[1:4]);roots=sys.argv[4:];r=random.Random(tag);best={};jobs=[]
    pairs0=list(combinations(('F5','F7','D9','C6','E5'),2))
    for i in range(n):
        pair=r.choices(pairs0,weights=[4 if 'F5' in t else 2 if 'E5' in t else 1 for t in pairs0])[0]
        jobs.append((i,r.choice(roots),pair,r.choice('lllrud'),r.choice('lllurd'),r.choice('rrrlud'),r.choice('dlurd'),r.choice((0,1,1,2)),r.choice((0,0,0,0,-185,-85,35,125))))
    with ProcessPoolExecutor(w,initializer=warm) as pool,(here/f'split-blessing-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as log:
        for v,q in pool.map(play,jobs,chunksize=4):
            print(json.dumps(v),file=log);key=v['root'],tuple(v['pair']),v['gr'],v['air'],v['gun']
            ranks=((v['k'],v['f']),(-v['h'],v['f']),((v['snow'] or 0)+(v['wolf'] or 0),v['k']))
            if any(x>best.get((key,j),()) for j,x in enumerate(ranks)):
                (here/f'split-blessing-{tag}-{v["i"]}-request.json').write_text(json.dumps(q,indent=2),encoding='utf8')
                for j,x in enumerate(ranks):best[key,j]=max(x,best.get((key,j),()))
