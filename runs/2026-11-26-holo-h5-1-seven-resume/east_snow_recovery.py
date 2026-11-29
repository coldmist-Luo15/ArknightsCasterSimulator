"""Cover the eastern crossing with Snow while Mostima is redeploying."""
from two_decoys import *

if __name__=='__main__':
    w,tag,n=map(int,sys.argv[1:]);opts=[()]
    for dt,st,m in [('E9','D9','C6'),('D9','E9','C6'),('C6','D9','E9'),('E5','D9','E9'),
                    ('C6','F7','E9'),('D9','F7','E9'),('E9','F7','C6')]:
        for depart in (3500,3760,4000):
            for jt in (4320,4630,4940):
                opts.append((True,'F11',5,False,depart,m,4150,dt,jt,5345,True,st))
    rows=[json.loads(l) for l in (here/'two-decoys-271368.jsonl').read_bytes().splitlines() if l.endswith(b'}')]
    observed=[(v['battle'],v['map']) for v in rows if v['i']==36 and v['change']]
    seeds=list(dict.fromkeys([*observed,*trial_seeds(n,tag)]))
    run_rows(here/f'east-snow-recovery-{tag}.jsonl',play,[(i,p,a,b) for a,b in seeds for i,p in enumerate(opts)],w)
