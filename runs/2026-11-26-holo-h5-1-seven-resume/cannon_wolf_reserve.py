"""Test the first weak cannon branch with wolves used as the second decoy."""
from math import hypot
import sys

from experiment_rows import run_rows
from late_intercept import Intercept
from logos_damage_response import evaluate
from observed_timeline import B, E, FIRST_GUN, L, M, S, SPONSOR, W, cast, here, out, price, put, ready
from study import plan


class Rotate(Intercept):
    def prepare(self,q):
        q=super().prepare(q)
        if self.label.startswith('book-'):
            self.checkpoint_frame=1640
            _,tile,face=self.label.split('-')
            return plan(q,drop=[1662],add=[put(1662,B,tile,face)])
        return q

    def __call__(self,b,act,stats):
        inherited=super().__call__(b,act,stats)
        if not self.label.startswith('reserve'):
            return inherited
        f=b.frame
        gun=b.live.get(FIRST_GUN)
        if 2800<=f<=3230 and gun and 'redeem' in self.flags and 'second-bait' not in self.flags:
            clock=b.hostile.states.get(FIRST_GUN)
            if clock and clock.release and 1<=clock.release-f<=3 and any(a.uid==L for a in clock.targets):
                if gun.hp>=2200*2**32 and not b.disarmed(gun) and b.dp>=price(b,W) and W not in b.operators:
                    for r,c,tile in ((3,8,'D9'),(4,8,'E9'),(5,10,'F11')):
                        if (r,c) not in b.occupied() and hypot(gun.row-r,gun.col-c)<=2.18:
                            for frame,uid in ((3152,W),(3404,W),(6642,W),(9031,W)):
                                b.actions[frame]=[a for a in b.actions[frame] if a['operator_id']!=uid]
                            self.flags.add('second-bait')
                            self.second_tile=(r,c)
                            act(put(f,W,tile,'l'))
                            break
        if f==3054 and gun and 'redeem' in self.flags and ('second-bait' in self.flags or gun.hp>4800*2**32):
            b.actions[f]=[a for a in b.actions[f] if a['operator_id']!=B]
            self.flags.add('keep-book')
        if 2870<=f<=3280 and W in b.operators and 'second-bait' in self.flags and 'redeem-wolf' not in self.flags:
            if any(src.id==FIRST_GUN and center==self.second_tile for _,src,center,_,_ in b.hostile.shells):
                self.flags.add('redeem-wolf')
                act(out(f,W))
        if 'keep-book' not in self.flags:
            return inherited
        book=b.operators.get(B)
        if book and 'book-fire' not in self.flags and 3900<=f<=4770 and ready(book,f):
            if SPONSOR in {u.id for u in b.targets(book,book.handler.blast)}:
                self.flags.add('book-fire')
                act(cast(f,B))
                act(cast(f+(90 if self.label=='reserve' else 135),B))
        if book and 'book-out' not in self.flags and f>=4350 and (f>=4720 or SPONSOR in b.enemies and SPONSOR not in b.live and not book.handler.chant):
            self.flags.add('book-out')
            b.actions[6426]=[a for a in b.actions[6426] if a['operator_id']!=B]
            act(out(f,B))
        if 'redeem-wolf' in self.flags and 'wolf-return' not in self.flags and 6400<=f<=7350 and W not in b.operators and b.ready_at[W]<=f and b.dp>=price(b,W):
            self.flags.add('wolf-return')
            act(put(f,W,'F11','l'))
        if 'wolf-return' in self.flags and W in b.operators and f>=6700 and ready(b.operators[W],f):
            tag='wolf-2' if 'wolf-1' in self.flags and f>=9000 else 'wolf-1'
            if tag not in self.flags:
                self.flags.add(tag)
                act(cast(f,W))
        if 'book-out' in self.flags and 'book-return' not in self.flags and 7800<=f<=8300 and B not in b.operators and b.ready_at[B]<=f and b.dp>=price(b,B) and (5,6) not in b.occupied():
            self.flags.add('book-return')
            act(put(f,B,'F7','l'))
        return inherited


def play(job):
    return evaluate(job,Rotate(job[0]))


if __name__=='__main__':
    pairs=[(1283021025,1192836086),(338834029,808196347),(577475341,1623893665),
           (1935015943,1434738493),(1257960646,842931806),(953944070,1426910160)]
    run_rows(here/'cannon-wolf-reserve-probe.jsonl',play,[(m,'probe',s,t) for s,t in pairs for m in sys.argv[1:]],4)
