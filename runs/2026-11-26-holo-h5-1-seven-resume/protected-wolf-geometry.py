"""Find Marcille placements that can reach both the central cannon and the key drone lanes."""
import json
from checkpoint import Checkpoint

from arkengine.attack_range import circle_in_range, range_cells
from arkengine.marcil_blast import blast_geometry
from checkpoint import Checkpoint
from observed_timeline import B,E,M,S,T,W,here,tables
from pinned_inputs import warm
from study import put

if __name__=='__main__':
    warm()
    path=here/'logos-response-threat-guard-1628992184-818739297.json'
    q=json.loads(path.read_bytes())['request']
    cp=Checkpoint(q,6570)
    b=cp.node(q['actions'],end=9290)
    book=b.operators[B]
    high=[(r,c) for r in range(b.rows) for c in range(b.cols) if b.scene.tile(r,c)['heightType']=='HIGHLAND']
    rule={}
    for tile in ('C6','E5','D9','E9','F5','F7','F11'):
        for direction in 'lrud':
            action=put(6426,B,tile,direction)
            _,zone,_,shard=blast_geometry(tables,book.card,book.handler.ev,
                      dict(placement=action,rows=b.rows,cols=b.cols,high_tiles=high))
            rule[tile+direction]=(zone,shard)
    tick=b.hostile.coroutines
    def observe():
        tick()
        if b.frame not in (6590,6680,6770,6870,6950,7022,7140,7480,7880,8120,8240,8290,8460,8710,8950,9170):
            return
        f=b.frame
        gates=('w0-f7-a1-n0','w0-f7-a2-n0','w0-f9-a0-n0','w0-f9-a1-n0','w0-f9-a7-n0','w0-f11-a9-n0','w0-f12-a1-n0')
        targets=[b.live[e] for e in gates if e in b.live and not b.live[e].cursor.hidden]
        print(f,[(e.id,round(e.row,2),round(e.col,2),round(e.hp/2**32)) for e in targets],
              dict((tag,[e.id for e in targets if circle_in_range(e.row,e.col,e.radius,cells,box_query=True)]) for tag,(cells,_) in rule.items() if tag[:2] in ('C6','F7','F5')),flush=True)
    b.hostile.coroutines=observe
    b.run()

