"""Place the one sponsor-dropped jammer, then play the remaining drone lanes."""
from aphris import *


def defend(t, name, extras, remove=(), ground=False):
    prev=json.loads((OUT/'sponsor_crossfire-request.json').read_bytes())
    orig=json.loads((OUT/'drawing_two_a2-request.json').read_bytes())
    avoid=set(remove)|{a['frame'] for a in orig['actions'] if a not in prev['actions']}|{6950,7330}
    extra=[a for a in prev['actions'] if a not in orig['actions'] and a['frame'] not in remove]
    return trial(t,name,extra+extras,remove=avoid,rune_swap=('token_build_b','token_build_a') if ground else None)


if __name__=='__main__':
    t=PinnedTables()
    dev='trap_006_antidr'
    for name,dr,dc,er,ec in [('floor_e7',4,6,5,6),('floor_e8',4,7,5,6),('high_shelter',5,6,5,4)]:
        d=defend(t,name,[place(6743,dev,dr,dc,'LEFT'),place(6940,EYJA,er,ec,'LEFT'),button(7290,EYJA)],ground=name!='high_shelter')
        print(d['events'][-1])
