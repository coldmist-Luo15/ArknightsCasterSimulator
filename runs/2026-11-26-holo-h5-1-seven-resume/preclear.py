from study import *

q=load('jam_f9_snow_f7')
for name,tile,direction in [('forward_logos','F5','r'),('lower_logos','C6','u')]:
    v=plan(q,add=(put(940,L,tile,direction),cast(1395,L),out(1770,L)))
    run(name,v,True,[(W,2861,3280,'首次狼群'),(M,3400,4060,'减速第一批六架A1')])
# Marcille's first appearance draws the approaching aircraft off the F11 caster.
# Preserve her mana in hand so the next detonation can reach the lower lane.
marc=plan(q,drop=(3035,3261,4600,4855,5450,6939,7185),add=(put(3035,B,'D9','u'),out(3261,B),put(4490,E,'E9','l'),cast(5040,E),out(5450,E),put(6950,B,'F11','d'),cast(6968,B)))
run('reserve_blast',marc,True,[(W,2861,3280,'首次狼群'),(E,4490,5040,'第一批六架A1')])
# Removing the reinforcement group eliminates all three late artillery spawns.
src=json.loads((here.parent/'2026-11-26-holo-h5-1-24-21/request.json').read_bytes())
half=plan(q,drop=[x['frame'] for x in q['actions']],add=src['actions'],runes={'emppnt_level_up_2':'global_costrecovery_2','token_build_a':'token_build_b'})
run('single_artillery',half,True)
