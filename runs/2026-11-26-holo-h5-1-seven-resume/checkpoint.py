"""Branch a search battle at an after-tick boundary. Final verification always starts at F0."""
import types
from collections import defaultdict
from copy import deepcopy
from study import *

class Checkpoint:
    def __init__(self, q, start):
        self.start=start
        original=dict(q,end_frame=start-1)
        self.prefix=RecalBattle(tables,original)
        report=self.prefix.run()
        self.playable=report['stop']=='requested_frame'
        self.prefix_report=report

    def node(self, actions, end=None):
        source=self.prefix
        shared=[source.tables,source.scene,source.cards,source.navigation,source.clocks,
                source.schedule,source.tiles,*source.tables._cache.values()]
        if isinstance(source.snow,types.ModuleType):
            shared.append(source.snow)
        for h in source.handlers:
            for key in ('ev','evidence','card','characters'):
                item=getattr(h,key,None)
                if item is not None:
                    shared.append(item)
        memo={id(o):o for o in shared}
        memo[id(source.events)]=list(source.events)
        b=deepcopy(source,memo)
        b.frame=self.start
        b.actions=defaultdict(list)
        for a in actions:
            if a['frame']>=self.start:
                b.actions[a['frame']].append(a)
        b.request={k:v for k,v in b.request.items() if k!='end_frame'}
        b.request['actions']=actions
        if end is not None:
            b.request['end_frame']=end
        return b

if __name__=='__main__':
    from time import perf_counter
    for name,cut in [('volcano_lower_lane',6880),('bend_a2',4708)]:
        q=load(name)
        d=run_caster_stage(tables,q)
        t=perf_counter();cp=Checkpoint(q,cut)
        print('prefix',name,round(perf_counter()-t,3),flush=True)
        for _ in range(2):
            t=perf_counter();b=cp.node(q['actions'])
            print('clone',round(perf_counter()-t,3),flush=True)
            d2=b.run()
            assert d==d2,[(k, str(d[k])[:60],str(d2[k])[:60]) for k in d if d[k]!=d2[k]]
            print('identical',d2['kills'],d2['through_frame'],'suffix',round(perf_counter()-t,3),flush=True)
