from study import *

q = load('volcano_lower_lane')
skill2 = {L: dict(operator_id=L,skill=2,module='D')}

def run_parts(name, start, extra=(), replace=(), squad=skill2):
    v = plan(q,drop=(721,970,2030,*replace), add=(*start,*extra), squad=squad)
    return run(name,v,True)

snow = (put(361,S,'E5','r'),cast(704,S),out(2040,S))
for name,front,extra in [
    ('beam_early',snow,(put(940,L,'F7','r'),cast(1370,L),out(1920,L))),
    ('beam_holds',snow,(put(940,L,'F7','r'),cast(1370,L),cast(3140,L),out(3900,L))),
    ('beam_e5_upper',(put(361,S,'E5','u'),cast(704,S),out(2040,S)),(put(940,L,'F7','r'),cast(1370,L),out(1920,L))),
]:
    run_parts(name, front, extra)
# A fresh backline lock takes the late A1 on the lower lane if the sponsor drops its card.
late = plan(q,squad=skill2,drop=(5451,5910,6939,7460),add=(put(5451,E,'E9','r'),cast(5910,E),put(6939,L,'F11','d'),cast(7080,L)))
run('beam_lower_exit',late,True)
