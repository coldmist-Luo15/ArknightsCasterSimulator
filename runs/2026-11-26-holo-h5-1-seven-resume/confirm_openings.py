"""Evaluate the first strong alternative openings on a fresh sample."""
from aphris_turning_opening import play
from experiment_rows import run_rows
from study import here
from tools.run_caster_seeds import trial_seeds
import sys

if __name__=='__main__':
    w,tag,n=map(int,sys.argv[1:])
    roots=[(),(3,2365,0,2670,3054,2219,'F5','r'),(3,2440,22,2520,3054,2219,'F5','r')]
    run_rows(here/f'confirm-openings-{tag}.jsonl',play,
             [(i,p,a,b) for a,b in trial_seeds(n,tag) for i,p in enumerate(roots)],w)
