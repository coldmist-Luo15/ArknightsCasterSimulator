from study import *

def original():
    source=load('marks-3086-370')
    return plan(source,drop=[a['frame'] for a in source['actions'] if a['frame']>=2600],squad={E:dict(operator_id=N,skill=2,module='X')})

if __name__=='__main__':
    q=original()
    actions=[out(2605,B),out(2764,T),put(2770,N,'E5','r'),cast(2750,L),cast(2860,N),cast(2990,N),cast(3140,N),cast(3340,N),
             put(3290,W,'F11','l'),out(3510,L),out(3520,N),put(3730,M,'E9','l'),cast(3740,W),cast(4390,M),
             put(5360,S,'F5','r'),cast(5630,S),put(5980,B,'F7','l'),cast(6020,B),cast(6450,W),put(6430,T,'C6','u'),cast(6750,T)]
    d=run('night-probe',plan(q,add=actions),True)
    print([(e['frame'],e['kind'],e.get('target'),e.get('reason'),e.get('damage')) for e in d['events'] if e['kind'].startswith('nymph_s2') or e.get('operator_id')==N and e['kind']=='skill_rejected'],flush=True)
