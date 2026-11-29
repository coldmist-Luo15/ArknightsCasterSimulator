from study import *

src=load('volcano_lower_lane')
no_actions=[a['frame'] for a in src['actions']]
roster={L:dict(operator_id=L,skill=2,module='D'),A:dict(operator_id=T,skill=3,module='X')}
first=[put(361,S,'E5','r'),cast(704,S),put(936,L,'F7','r'),cast(1242,L),out(1670,S)]
for mb,mt in [('l','l'),('d','l'),('r','l'),('l','d'),('d','d'),('d','r')]:
    name=f'opening_{mb}_{mt}'
    ops=first+[put(1662,B,'F5',mb),put(1940,T,'E5',mt),cast(2248,T),cast(2768,L),
               put(3330,W,'F11','l'),put(3690,M,'E9','l'),cast(3880,W),cast(4300,M),
               cast(4730,L),cast(4850,B),cast(4620,T),cast(5750,S)]
    v=plan(src,drop=no_actions,add=ops,squad=roster)
    (here/(name+'-request.json')).write_text(json.dumps(v,ensure_ascii=False,indent=2),encoding='utf8')
    if __name__=='__main__':
        run(name,v,True)
