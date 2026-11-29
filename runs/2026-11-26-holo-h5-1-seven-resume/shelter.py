tail=(6896,6900,6970,7150,7365)
def shelter(name,jam,snow,fire,skilltime=7190,firetime=7365,ground=False):
    extra=[put(6896,J,jam,'l'),put(6902,S,snow,'l'),put(6970,E,fire,'l'),cast(skilltime,S),cast(firetime,E)]
    q=plan(drop=tail,add=extra,runes={'token_build_b':'token_build_a'} if ground else None)
    return run(name,q,True,[(S,6900,skilltime,'控住第九片段的上路'),(E,6970,firetime,'火山覆盖上路A1')])
shelter('right_jam', 'E9','D9','F11',7150)
shelter('gate_snow', 'E9','F11','D9',7150)
shelter('gate_volcano','F7','D9','F11',7150)
shelter('sky_snow','F7','F11','E9',7150)
shelter('diagonal_jam','E8','F11','D9',7150,7380,True)
