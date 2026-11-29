"""Carry the first wolf pack into the gap left by Mostima's opening redeployment."""
from two_decoys import *

if __name__=='__main__':
    w,tag,n=map(int,sys.argv[1:]);opts=[()]
    for wf in (3760,3900,4030,4150,4280,4350):
        for site in ('E5','E9','C6',''):
            for l in (4110,4230):
                opts.append((True,'F11',5,False,wf,'C6' if site=='E9' else 'E9',l,site,4240,5345,True))
    rows=[json.loads(l) for l in (here/'two-decoys-271368.jsonl').read_bytes().splitlines() if l.endswith(b'}')]
    observed=[(v['battle'],v['map']) for v in rows if v['i']==36 and v['change']]
    seeds=list(dict.fromkeys([*observed,*trial_seeds(n,tag)]))
    run_rows(here/f'wolves-cover-{tag}.jsonl',play,[(i,p,a,b) for a,b in seeds for i,p in enumerate(opts)],w)
