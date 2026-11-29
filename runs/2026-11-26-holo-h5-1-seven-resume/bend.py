from study import *

src=load('volcano_lower_lane')
def release(f,key):
    return dict(frame=f,operator_id=A,kind='relay_withdraw',relay=key)
def save(name,actions,drop=(4465,4720,4730,4740)):
    v=plan(src,drop=drop,add=actions)
    (here/(name+'-request.json')).write_text(json.dumps(v,ensure_ascii=False,indent=2),encoding='utf8')

# A straight initial D-row shot reaches the choke without consuming all three relays.
front=(put(4465,A,'D9','l'),)
for name,early,late in [
    ('bend_frost', [('D5','l'),('D3','u')], [(5399,'F3','r')]),
    ('bend_a2', [('D6','l'),('D4','u')], [(5399,'F4','r')]),
    ('bend_lower', [('D6','l'),('D5','d')], [(5400,'C5','l')]),
    ('bend_sponsor', [('D7','l'),('D5','d')], [(5400,'B5','r')]),
    ('bend_gather', [('D7','l')], [(5400,'D4','u'),(5420,'F4','r')]),
    ('bend_two_phases', [('D7','l'),('D4','u')], [(5399,'F4','r')]),
]:
    ops=list(front)+[relay(4720+i*10,'abc'[i],tile,face) for i,(tile,face) in enumerate(early)]
    ops += [relay(f,'abc'[len(early)+i],tile,face) for i,(f,tile,face) in enumerate(late)]
    save(name,ops)
# Open one junction after Marcille's last explosion. It immediately rotates the rest of the beam.
for f in (5360,5400,5480):
    save('switch_f7_'+str(f),[release(f,'b'),relay(f+601,'b','F6','d')],drop=())
    save('open_south_'+str(f),[release(f,'c'),relay(f+601,'c','C7','l')],drop=())
