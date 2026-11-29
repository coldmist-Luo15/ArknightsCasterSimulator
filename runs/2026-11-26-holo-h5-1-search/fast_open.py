from trial import *
t=PinnedTables()
r=json.loads((OUT/"trials/fast22-F7-request.json").read_bytes())
for uid,pos,face,at in ((EY,"F7","DOWN",530),(EY,"E9","LEFT",530),(EY,"D9","LEFT",530),(AP,"F7","DOWN",520)):
    for seed in (2,12):
        if uid==AP:
            r["squad"][0]["skill"]=2
            first=[put(421,AP,pos,face),dict(put(515,AP,"D7","LEFT"),kind="relay_deploy",relay="1"),op(at,AP)]
        else:
            first=[put(271,EY,pos,face),op(at,EY),op(at+55,EY)]
        acts=first+[put(940,SN,"E5","RIGHT"),op(1190,SN),put(1520,LO,"F11","LEFT"),op(1975,LO)]
        run(t,dict(r,actions=acts,battle_random_seed=seed),f"quick-{uid[5:8]}-{pos}-{seed}")
