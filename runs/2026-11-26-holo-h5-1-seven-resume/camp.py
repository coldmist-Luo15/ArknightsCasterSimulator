halfcamp={'emppnt_more_2':'global_costrecovery_2'}
halfsoft={'airforce_lazerd_2':'global_costrecovery_2'}
def opening(name, steps, runes, required=()):
    q=plan(drop=[a['frame'] for a in base['actions']],add=steps,runes=runes)
    return run(name,q,True,required)
snowopen=[put(721,S,'F7','r'),cast(970,S)]
opening('no_cannon_early_wolves',snowopen+[put(1950,W,'F11','l'),cast(2600,W),put(3090,L,'E9','l'),cast(3548,L),cast(3520,S),put(4460,M,'D9','l'),cast(5120,M),cast(5060,W)],halfcamp,[(W,1950,2600,'首轮狼群'),(L,3090,3548,'拦截首架A1')])
opening('no_cannon_early_volcano',snowopen+[put(1880,E,'E9','l'),cast(2920,E),put(3100,W,'F11','l'),cast(3595,W),cast(3540,S),put(4500,A,'D9','u'),cast(4715,A),relay(4730,'a','F9','l'),relay(4740,'b','F7','d')],halfcamp,[(E,1880,2920,'火山迎击首架A1'),(W,3100,3595,'狼群')])
covered=plan(drop=(5451,5910,6896,6900,6970,7150,7365),add=(put(5710,S,'E9','l'),cast(6095,S),put(6041,L,'F7','d'),cast(6500,L),put(6900,J,'D9','u'),put(7070,E,'F5','r'),cast(7450,E)))
run('cover_ready',covered,True,[(S,5710,6095,'寒地雪线'),(L,6041,6500,'拦截A2弹道')])
short=plan(drop=(3035,3261,3400,4060,4943,5451,5910,6896,6900,6970,7150,7365),add=(put(3020,E,'D9','u'),out(3250,E),put(3470,L,'E9','l'),cast(3930,L),put(5750,S,'F7','l'),cast(6040,S),cast(6100,L),put(6900,J,'D9','u')),runes=halfsoft)
run('lighter_drones',short,True,[(W,2861,3280,'首轮狼群'),(L,3470,3930,'第一组六架的削弱')])
