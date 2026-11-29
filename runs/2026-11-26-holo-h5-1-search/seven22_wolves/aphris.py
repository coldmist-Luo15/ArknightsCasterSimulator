"""Seven-caster replay, with an S3 beam crossing both drone approach lanes."""
from replay import *
from functools import lru_cache
from arkengine.caster_catalog import caster_loadout_options, pick_caster

APH = 'char_4229_aphris'
load_options = lru_cache(maxsize=1)(caster_loadout_options)


def relay(frame, name, row, col, face):
    return dict(place(frame, APH, row, col, face), kind='relay_deploy', relay=name)


def trial(tables, name, extra, remove=(), rune_swap=None):
    q = json.loads((OUT/'drawing_two_a2-request.json').read_bytes())
    q['squad'][-1] = pick_caster(load_options(tables),APH,3,branch='BLA-Y')
    if rune_swap is not None:
        old,new=rune_swap
        assert old in q['recal_rune_ids'] and new not in q['recal_rune_ids']
        q['recal_rune_ids'] = [new if k==old else k for k in q['recal_rune_ids']]
    q['actions'] = [a for a in q['actions'] if a['operator_id'] != DURIN and a['frame'] not in remove]+extra
    d = RecalBattle(tables,q).run()
    assert d['score']==22 and d['squad_size']==7
    for suffix,data in (('request',q),('result',d)):
        (OUT/(name+'-'+suffix+'.json')).write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')
    print(name,d['through_frame'],d['kills'],[(e['frame'],e['kind'],e.get('operator_id'),e.get('target'),e.get('reason')) for e in d['events'] if e['kind'] in ('enemy_escaped','enemy_killed','operator_defeated','deploy_rejected','relay_deploy_rejected','skill_button_rejected') and e['frame']>2300],flush=True)
    return d


if __name__=='__main__':
    t=PinnedTables()
    early=[place(1200,APH,4,4,'DOWN'),button(1420,APH),relay(1430,'a',2,4,'RIGHT'),relay(1440,'b',2,6,'UP'),relay(1460,'c',5,6,'LEFT')]
    trial(t,'beam_frost',early)
    # The left-running line from D9 turns down the A2 lane at column 5, then west across the A1s.
    late=[place(5501,APH,3,8,'LEFT'),button(5715,APH),relay(5725,'a',3,5,'DOWN'),relay(5735,'b',1,5,'LEFT'),relay(5745,'c',1,3,'UP'),place(5710,SNOW,5,6,'LEFT'),button(5955,SNOW)]
    trial(t,'beam_a2',late,remove=(5707,6200))
