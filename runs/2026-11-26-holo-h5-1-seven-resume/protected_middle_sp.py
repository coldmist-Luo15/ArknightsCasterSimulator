"""Read Mostima's gauge and actual Mantra field membership before the central shell."""
from observed_timeline import E,M,T,RecalBattle,load,put,plan,out,tables
from pinned_inputs import warm

warm()
mid='w0-f9-a1-n0'
for seed,terrain in ((1628992184,818739297),(1531638222,751384477),(1624788854,1009010171),(991248629,955226368)):
    q=plan(load('nov27-bait-clear-tail'),drop=[2899,2953],add=[put(2869,E,'D9','l'),out(2953,E)])
    q.update(battle_random_seed=seed,map_random_seed=terrain,end_frame=8700)
    b=RecalBattle(tables,q);tick=b.hostile.coroutines
    def observe():
        tick()
        if b.frame in (4560,4700,4900,5400,5650,5800,8100,8200,8240,8260,8269,8270,8300,8350,8460,8550,8650):
            a=b.operators.get(M)
            t=b.operators.get(T)
            e=b.live.get(mid)
            phase=b.hostile.states.get(mid)
            print(seed,b.frame,round(a.handler.gauge.state.points,2) if a else None, a.handler.active if a else None,
                  bool(t and t.handler.active),bool(t and mid in t.handler.members),
                  phase and phase.release, [x.uid.split('_')[-1] for x in phase.targets] if phase else None,
                  bool(e and b.mantra and b.mantra.can_interrupt(e)),flush=True)
    b.hostile.coroutines=observe;b.run()
