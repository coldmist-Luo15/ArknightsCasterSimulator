"""Advance saved late-game branches and cross-check any complete clear on held-out seeds."""
from pathlib import Path
import json,sys,subprocess
here=Path(__file__).resolve().parent
def read(path):
    if not path.exists():return []
    rows=[]
    with path.open(encoding='utf8') as stream:
        for line in stream:
            try:rows.append(json.loads(line))
            except json.JSONDecodeError:break
    return rows
def poolnames(tag):
    name=f'axis-search-{tag}'
    rows=read(here/(name+'.jsonl'))
    rows=[x for x in rows if (here/(name+'-'+str(x['i'])+'-request.json')).exists()]
    if not rows:return []
    orders=(lambda x:(x['k'],x['f'],-x['h']),lambda x:(-x['h'],x['k']),lambda x:(x['ak'],x['low'],x['k'],-x['h']),lambda x:(x['low'],x['ak'],-x['h']),lambda x:(x['f'],-x['near']))
    return list(dict.fromkeys(name+'-'+str(max(rows,key=f)['i']) for f in orders))
def search(tag,root,cut,extra,w):
    dest=here/f'axis-search-{tag}'
    prog=here/(dest.name+'.stdout')
    if (here/(dest.name+'.complete')).exists():return poolnames(tag)
    if prog.exists() and poolnames(tag):
        # Preserve a previous interrupted run and seed the next unique batch from its saved axes.
        return poolnames(tag)
    donors=[x for x in dict.fromkeys(extra) if x!=root and (here/(x+'-request.json')).exists()]
    with prog.open('w',encoding='utf8') as out,(here/(dest.name+'.stderr')).open('w',encoding='utf8') as err:
        result=subprocess.run([sys.executable,str(here/'adaptive_axis.py'),str(tag),str(w),str(cut),'64','40',root,*donors[:8]],stdout=out,stderr=err)
    if result.returncode:
        print('failed',tag,result.returncode,flush=True);return poolnames(tag)
    (here/(dest.name+'.complete')).write_text('finished',encoding='utf8')
    return poolnames(tag)
def main():
    w=int(sys.argv[1]);previous=[]
    for tag,root,cut,parent in [(271241,'crossfire-seed-1366782771',7550,271239),(271242,'crossfire-seed-919131637',7150,271240),
                                (271243,'nov27-fire-55',6150,271239),(271244,'nov27-54-crossfire',8650,271243),
                                (271245,'crossfire-seed-1872340855',8450,271240),(271246,'nov27-fire-55',5240,271244)]:
        prior=poolnames(parent);q=json.loads((here/(root+'-request.json')).read_bytes())
        compatible=[n for n in prior if json.loads((here/(n+'-request.json')).read_bytes()).get('battle_random_seed')==q.get('battle_random_seed')]
        base=compatible[0] if compatible else root
        batch=search(tag,base,cut,[root,*prior,*previous,'nov27-fire-55','nov27-54-crossfire','nov27-east-overlap','nov27-full-54-late'],w)
        print('finished',tag,batch,flush=True)
        for name in batch:
            source=int(name.split('-')[-2]);idx=int(name.split('-')[-1])
            row=next((r for r in read(here/f'axis-search-{source}.jsonl') if r['i']==idx),{})
            if row.get('stop')=='stage_victory_projected' and not row.get('unresolved'):
                from study import load,run
                d=run('formal-clear-'+name,load(name),True)
                if d['stop']=='stage_victory_projected' and d['remaining_life']==1 and d['scheduled']==d['spawned']==d['kills'] and not d['combat_unresolved']:
                    print('FORMAL CLEAR',name,flush=True)
                    subprocess.run([sys.executable,str(here/'pairs.py'),'2026112622','100',str(w),name],check=True)
                    return
        previous=batch
if __name__=='__main__':main()
