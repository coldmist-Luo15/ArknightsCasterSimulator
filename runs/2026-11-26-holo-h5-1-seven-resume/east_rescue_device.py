"""Use the vacated eastern high ground to slow the first fast group during Mostima's cooldown."""
from two_decoys import *

if __name__=='__main__':
    w,tag,n=map(int,sys.argv[1:])
    opts=[(),(True,'F11',5,False,3500,'C6',4150)]
    for dt in ('E9','D9'):
        for dam in (4230,4470,4660,4810,4970):
            for north in (0,5345):
                opts.append((True,'F11',5,False,3500,'C6' if dt=='E9' else 'E9',4150,dt,dam,north))
    rows=[json.loads(l) for l in (here/'two-decoys-271368.jsonl').read_bytes().splitlines() if l.endswith(b'}')]
    observed=[(v['battle'],v['map']) for v in rows if v['i']==36 and v['change']]
    seeds=list(dict.fromkeys([*observed,*trial_seeds(n,tag)]))
    run_rows(here/f'east-rescue-{tag}.jsonl',play,[(i,p,a,b) for a,b in seeds for i,p in enumerate(opts)],w)
