"""Spend the sponsor drop immediately when the two-decoy recovery runs behind."""
from two_decoys import *

if __name__=='__main__':
    w,tag,n=map(int,sys.argv[1:])
    opts=[(),(True,'F11',5,False,3500,'C6',4150)]
    for tile in ('E5','F5','C6'):
        for device_after in (4160,4560,4750):
            for return_m in ('E9','C6'):
                snow=5345 if tile!='F5' else 0
                opts.append((True,'F11',5,False,3500,return_m,4150,tile,device_after,snow))
    rows=[json.loads(l) for l in (here/'two-decoys-271368.jsonl').read_bytes().splitlines() if l.endswith(b'}')]
    observed=[(v['battle'],v['map']) for v in rows if v['i']==36 and v['change']]
    seeds=list(dict.fromkeys([*observed,*trial_seeds(n,tag)]))
    run_rows(here/f'two-decoys-device-{tag}.jsonl',play,[(i,p,a,b) for a,b in seeds for i,p in enumerate(opts)],w)
