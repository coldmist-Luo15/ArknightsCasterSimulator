"""Replay an E5 snow and F7 Logos opener, then put the second burst onto the sponsor's first circuit."""
from trial import *
from arkengine.caster_catalog import caster_loadout_options, pick_caster

t=PinnedTables()
menus=caster_loadout_options(t)
q=json.loads((OUT/"trials/income-original-request.json").read_bytes())
NY="char_4146_nymph"
MC="char_4141_marcil"
q["squad"]=[pick_caster(menus,uid,3,branch=branch) for uid,branch in (
    (SN,"PLX-Y"),(LO,"CCR-D"),(NY,"PRI-Y"),(MC,"SPC-Y"),
    (MO,"SPC-Y"),(EY,"CCR-X"),(LA,"FUN-X"))]
start=[put(361,SN,"E5","RIGHT"),op(704,SN),put(935,LO,"F7","RIGHT")]
for tag,snow_exit,logos_cast,fire_tile,fire_frame in (("top",1740,1780,"F5",2960),("middle",1750,1800,"F7",2970),("lower",1720,1920,"C6",2950)):
    # Empty E5 for the circuit; F7 stays occupied throughout the unswitched opening.
    if fire_tile=="F7": fire_tile="E5"
    ally_tile="F5" if fire_tile=="E5" else "E5"
    acts=[*start,op(snow_exit,SN,"withdraw"),op(logos_cast,LO),
          put(1755,MC,fire_tile,"LEFT" if fire_tile!="C6" else "UP"),op(fire_frame,MC),
          put(2290,NY,ally_tile,"LEFT"),op(2870,NY),
          put(2860,LA,"F11","LEFT"),op(3215,LA),
          put(3650,MO,"E9","LEFT"),op(4320,MO),
          put(4300,EY,"D9","LEFT"),op(4765,EY),
          op(4420,LO),op(5750,LA)]
    run(t,dict(q,actions=sorted(acts,key=lambda a:a["frame"])),"sponsor-open-"+tag)
