late=(6896,6900,6970,7150,7365)
void_relay=lambda f,key: dict(frame=f,operator_id=A,kind='relay_withdraw',relay=key)
q4=plan(drop=late,add=(put(6041,S,'F7','l'),cast(6290,S),put(6900,J,'D9','u'),put(6980,E,'F5','r'),cast(7365,E)))
q5=plan(drop=late,add=(void_relay(5452,'b'),put(5454,S,'F7','l'),cast(5700,S),put(6900,J,'D9','u'),put(6980,E,'F5','r'),cast(7365,E)))
q6=plan(drop=(5451,5910,*late),add=(put(5451,S,'E9','l'),cast(6030,S),put(6041,L,'F7','l'),cast(6500,L),put(6900,J,'D9','u'),put(7065,E,'F5','r'),cast(7460,E)))
q7=plan(drop=(5451,5910,*late),add=(put(5451,S,'E9','l'),cast(6100,S),put(5800,L,'F5','r'),cast(6260,L),put(6896,J,'D9','u'),put(7070,E,'F7','r'),cast(7480,E)))
for name,q in [('snow_lane',q4),('snow_early_lane',q5),('snow_cover',q6),('stagger_arts',q7)]:
    res=run(name,q,True)
