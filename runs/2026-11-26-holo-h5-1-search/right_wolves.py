from trial import *
t=PinnedTables()
r=json.loads((OUT/"snow22/first-laser-request.json").read_bytes())
for c in r['squad']:
    if c['operator']=='荒芜拉普兰德':c['skill']=3
r['squad'].append(dict(operator="玛露西尔",skill=3,module="Y"))
MA="char_4141_marcil"
base=[a for a in r['actions'] if a['frame'] in (272,800,934,1505,1592,2170)]
base+=[op(1210,EY,"withdraw"),op(2660,SN,"withdraw"),op(3000,LO,"withdraw"),
       put(2861,LA,"F11","LEFT"),op(3178,LA)]
for tag,acts in [
    ("key",[put(2920,MO,"D9","LEFT"),op(3599,MO),put(3820,AP,"E9","LEFT"),op(4050,AP)]),
    ("blast",[put(2940,MA,"D9","UP"),op(2978,MA),put(3720,MO,"E9","LEFT"),op(4370,MO)]),
    ("beam",[put(2840,AP,"E9","LEFT"),op(3060,AP),put(3800,MO,"D9","LEFT"),op(4451,MO)]),
    ("west",[put(2800,MO,"C6","RIGHT"),op(3550,MO),put(3840,MA,"E9","LEFT"),op(3890,MA)])
]:
    end=[put(4920,EY,"F7","LEFT"),op(5230,EY),op(5400,LA),put(6350,SN,"E5","RIGHT"),op(6600,SN)]
    run(t,dict(r,actions=sorted(base+acts+end,key=lambda a:a["frame"])),"rhs22-"+tag)
