from study import *

for key,deploy in [('left','l'),('down','d'),('right','r')]:
    baseq=load('opening_'+deploy+'_l')
    for frame in (1710,1810,1910,2010):
        name=f'chant_{key}_{frame}'
        v=plan(baseq,drop=(4850,),add=(cast(frame,B),))
        (here/(name+'-request.json')).write_text(json.dumps(v,ensure_ascii=False,indent=2),encoding='utf8')
        if __name__=='__main__':
            run(name,v,True)
