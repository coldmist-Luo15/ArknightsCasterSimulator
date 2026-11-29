"""Replay the earliest configured arrival bound for Volcano as a sensitivity check."""
import json
import sys
from math import hypot

from observed_timeline import here,tables,run_caster_stage
from arkengine.recal_eyja import EyjaCombat,paracurve_horizontal_step,single


ADVANCE=EyjaCombat._advance


def early(self,shot):
    if not shot.volcano:
        return ADVANCE(self,shot)
    target=shot.target
    if not target.alive:
        return False
    goal=(target.col+shot.offset[0],target.row+shot.offset[1],shot.offset[2])
    speed=self.movers[True]
    before=hypot(goal[0]-shot.position[0],goal[1]-shot.position[1])
    shot.position,_=paracurve_horizontal_step(shot.position,goal,speed,self.b.dt,True)
    gap=hypot(goal[0]-shot.position[0],goal[1]-shot.position[1])
    shot.error=.0001 if before+shot.error<single(speed*self.b.dt)-1e-5 else shot.error+.0002
    if gap-shot.error>.100001:
        return True
    if gap+shot.error>=.099999:
        self._log('boundary_probe_earliest_arrival',target=target.id)
    bonus=self.bb['atk'] if self._active() and self.mode<self.b.frame else 0
    attack=shot.cached_attack if self.closed else self.b.attack(self.actor,bonus)
    self.b.arts(self.actor,target,attack,pen_raw=self.pen,kind='volcano_hit')
    if not self.closed and self.b.frame>=self.recover_from and target.level in ('ELITE','BOSS'):
        gauge=self.gauge.state
        gauge.points=min(gauge.maximum,gauge.points+self.hit_sp)
    return False


def outcome(r):
    leak=next(((e['frame'],e['target'],round(e['hp'])) for e in r['events'] if e['kind']=='enemy_escaped'),None)
    return (r['kills'],r['through_frame'],r['stop'],leak)


if __name__=='__main__':
    from pinned_inputs import warm
    warm()
    for name in sys.argv[1:]:
        state=json.loads((here/name).read_bytes())
        EyjaCombat._advance=early
        try:
            result=run_caster_stage(tables,state['request'])
        finally:
            EyjaCombat._advance=ADVANCE
        print(json.dumps({'file':name,'latest':outcome(state['result']),'earliest':outcome(result),
                         'shifted_hits':sum(e['kind']=='boundary_probe_earliest_arrival' for e in result['events'])}),flush=True)
