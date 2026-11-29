from study import *

q=load('volcano_lower_lane')
all_frames=[a['frame'] for a in q['actions']]
changes={L:dict(operator_id=L,skill=2,module='D')}
common=[put(361,S,'E5','r'),cast(704,S),put(940,L,'F7','r'),out(1770,S)]
rest=[put(3400,M,'C6','u'),cast(4060,M),put(4465,A,'D9','u'),put(4600,B,'E9','l'),
      cast(4710,A),relay(4720,'a','F9','l'),relay(4730,'b','F7','d'),relay(4740,'c','D7','l'),cast(4855,B)]
for name,ops in [
    ('fire_then_lock',[put(1505,E,'F5','r'),cast(1970,E),cast(2120,L),put(2500,W,'F11','l'),cast(3000,W)]),
    ('lock_then_fire',[put(1505,E,'F5','r'),cast(1870,E),cast(1850,L),put(2500,W,'F11','l'),cast(3000,W)]),
    ('snare_then_lock',[put(1505,W,'F5','r'),cast(1960,W),cast(2050,L),put(2230,E,'E5','r'),cast(2740,E)]),
    ('blast_then_lock',[put(1662,B,'F5','r'),cast(1685,B),cast(1940,L),put(2200,E,'E5','r'),cast(2660,E),put(2861,W,'F11','l'),cast(3280,W)]),
    ('frontlock_right',[put(1505,E,'F5','r'),cast(1900,E),cast(1970,L),put(1850,W,'E5','r'),cast(2340,W)]),
]:
    v=plan(q,drop=all_frames,add=common+ops+rest,squad=changes)
    run(name,v,True)
