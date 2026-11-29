from study import *

q=load('volcano_lower_lane')
def save(name,v):
    (here/(name+'-request.json')).write_text(json.dumps(v,ensure_ascii=False,indent=2),encoding='utf8')

for tile in ('E9','F10','G10','F11','E10','D9'):
    high=tile in ('E9','F11','D9')
    # After withdrawing the wolves the F11 tile can receive the device. Use Eyja on F7 and Snow on F11 only if available.
    if tile=='F11':
        v=plan(q,drop=(6896,6897,6939),add=(out(6894,W),put(6896,J,tile,'l'),put(6940,E,'E9','d')),runes={'token_build_a':'token_build_b'})
    else:
        v=plan(q,drop=(6896,),add=(put(6896,J,tile,'l'),),runes={'token_build_a':'token_build_b'} if high else None)
    save('device_'+tile,v)

for tile in ('F7','E9','F10','G9'):
    for start in (6765,6830):
        high=tile=='E9'
        v=plan(q,drop=(6896,6897,6902,6939,7143,7460),add=(
            put(start,J,tile,'l'),out(start+3,W),put(start+7,S,'F7' if tile!='F7' else 'E9','l'),
            put(6940,E,'F11','d'),cast(start+255,S),cast(7465,E)),
            runes={'token_build_a':'token_build_b'} if high or tile=='F7' else None)
        save(f'early_{tile}_{start}',v)

for name,drop,add,runes in [
    ('keep_most', (4943,), (cast(7450,M),),None),
    ('trim_most', (4943,), (out(4700,M),put(8380,M,'F7','d'),cast(9000,M)),None),
    ('early_snow', (6902,7143), (put(6680,S,'F7','d'),cast(6990,S)),None),
    ('back_mage', (), (), {'emppnt_more_2':'lunmag_strong_2'}),
    ('lower_hq', (3400,4943), (put(3400,M,'D9','d'),),None),
    ('snow_forward', (5451,5910,6902,7143), (put(5730,S,'E9','d'),cast(5975,S),put(5470,L,'E5','r'),cast(5940,L)),None),
    ('jam_sponsor', (), (), {'tyokai_immue_3':'tyokai_fightback_3'}),
]:
    save(name,plan(q,drop=drop,add=add,runes=runes))
