"""Use the extra Logos deployment window earned by a retreat immediately after the sponsor."""
from reserve_card import *
if __name__=='__main__':
    n,w,tag=map(int,sys.argv[1:4]);roots=sys.argv[4:];r=random.Random(tag);jobs=[];best={}
    for i in range(n):
        root=r.choice(roots);early=r.choices((4199,4238,4450,4720,4990,5260,5429),weights=(12,1,2,2,3,2,1))[0]
        front=r.choice((0,30,90,170,240,365,500,620))+early+3676
        late=r.choices((r.randrange(8320,9110,11),r.randrange(9070,9650,11),r.randrange(9550,10200,11),r.randrange(10100,10810,11)),weights=(2,3,6,4))[0]
        tile=r.choices(tiles,weights=(6,2,2,3,4,3,2))[0]
        target=r.choices(tiles,weights=(2,2,4,4,6,5,2))[0]
        alt=[target,*r.sample([x for x in tiles if x!=target],len(tiles)-1)]
        jobs.append((i,root,early,0,front,late,tile,r.choice('lldur'),alt,r.getrandbits(30)))
    with ProcessPoolExecutor(w,initializer=warm) as pool,(here/f'banked-volcano-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as log:
        for v,q in pool.map(run_trial,jobs,chunksize=4):
            if not v:continue
            print(json.dumps(v),file=log);key=v['root'],v['k'],v['a2'],bool(v['rs']),bool(v['ls'])
            ranks=((v['f'],-v['h']),(-v['h'],v['f']))
            if any(x>best.get((key,j),()) for j,x in enumerate(ranks)):
                (here/f'banked-volcano-{tag}-{v["i"]}-request.json').write_text(json.dumps(q,indent=2),encoding='utf8')
                for j,x in enumerate(ranks):best[key,j]=max(x,best.get((key,j),()))
