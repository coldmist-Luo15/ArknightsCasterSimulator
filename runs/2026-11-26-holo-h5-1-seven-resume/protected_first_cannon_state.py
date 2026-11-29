"""Inspect the first cannon before changing early skill windows."""
from checkpoint import Checkpoint
from observed_timeline import B,E,FIRST_GUN,L,SPONSOR,T,cast,load,out,put
from pinned_inputs import warm
from protected_bait import RESCUE_PROBE
from study import plan
from arkengine.attack_range import range_cells

warm()
for seed,terrain in RESCUE_PROBE[:3]+RESCUE_PROBE[-1:]:
    q=load('nov27-bait-clear-tail');q.update(battle_random_seed=seed,map_random_seed=terrain)
    cp=Checkpoint(q,2500)
    if not cp.playable:continue
    b=cp.node(q['actions'],end=3250);t=b.operators[T]
    print(seed,'ranges',[(d,range_cells(t.card['skill_range'],dict(t.place,direction=d),b.rows,b.cols)) for d in ('LEFT','RIGHT','UP','DOWN')],flush=True)
    tick=b.hostile.coroutines
    def observe():
        tick()
        f=b.frame
        if f in (2520,2590,2640,2690,2701,2730,2770,2840,2890,2950,3010,3100,3200):
            gun=b.live.get(FIRST_GUN);t=b.operators.get(T);l=b.operators.get(L);c=b.hostile.states.get(FIRST_GUN)
            if gun and l:
                print(f,round(gun.row,2),round(gun.col,2),round(gun.hp/2**32),round(l.handler.gauge.state.points,2),c.ready,c.release, bool(t and t.handler.active),flush=True)
    b.hostile.coroutines=observe
    b.run()
