from study import *

template=load('jam_f9_snow_f7')
for start in (6270,6200):
    q=plan(template,drop=[a['frame'] for a in template['actions'] if a['frame']>=6320],add=(cast(start,W),))
    b=RecalBattle(tables,q)
    def pickup(kind, **fields):
        if kind=='token_gained':
            raise StopIteration(b.frame)
        b.events.append(dict(frame=b.frame,kind=kind,**fields))
    b.log=pickup
    try:
        d=b.run(); print('no drop',start,d['through_frame'],flush=True);continue
    except StopIteration as e:
        f=e.args[0]
    shots=[(e['frame'],e['source']) for e in b.events if f-20<=e['frame']<=f and e['kind']=='enemy_spell_release' and e.get('target')==W]
    print('drop',start,f,'incoming',shots,'wolf alive',W in b.operators,flush=True)
    if W not in b.operators or shots:continue
    extra=[put(f+1,J,'F9','l'),put(f+5,S,'F7','l'),cast(f+248,S),out(start+1130,W),put(start+1132,E,'F11','l'),cast(start+1560,E)]
    run('preserve_wolves_'+str(start),plan(q,add=extra),True,[(W,f+1,start+1130,'留狼接下路A1')])
