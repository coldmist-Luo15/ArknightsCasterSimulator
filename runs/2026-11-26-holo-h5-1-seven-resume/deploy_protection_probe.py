"""Compare H5-1 with its existing deploy-protection component wired in locally."""
import json
import sys

from observed_timeline import J,L,here,tables,run_caster_stage
from arkengine.deployment import ManualDeploymentProtection
from arkengine.recal_battle import RecalBattle
from arkengine.recal_enemy_attacks import EnemyAttacks


TARGETS=EnemyAttacks._targets
HURT=RecalBattle.hurt
ACTIVE=ManualDeploymentProtection


def protected(actor,frame):
    return actor.uid!=J and ACTIVE(actor.deployed_frame).active_at(frame)


def targets(self,enemy,profile):
    actors=self.b.operators
    if not any(protected(a,self.b.frame) for a in actors.values()):
        return TARGETS(self,enemy,profile)
    self.b.operators={key:a for key,a in actors.items() if not protected(a,self.b.frame)}
    try:
        return TARGETS(self,enemy,profile)
    finally:
        self.b.operators=actors


def hurt(self,source,actor,damage,damage_type,kind):
    if protected(actor,self.frame):
        self.log('manual_deployment_damage_blocked',source=source.id,operator_id=actor.uid,attack_kind=kind)
        return 0
    return HURT(self,source,actor,damage,damage_type,kind)


def stamp(result):
    events=result['events']
    return dict(kills=result['kills'],stop=result['stop'],frame=result['through_frame'],
                first_leak=next(((x['frame'],x['target'],round(x['hp'])) for x in events if x['kind']=='enemy_escaped'),None),
                first_marks=[(x['frame'],x['target']) for x in events if x['kind']=='artillery_mark' and x['frame']<3500],
                first_logos=next((x['frame'] for x in events if x['kind']=='operator_defeated' and x['operator_id']==L),None),
                blocks=[(x['frame'],x['source'],x['operator_id']) for x in events if x['kind']=='manual_deployment_damage_blocked'])


if __name__=='__main__':
    from pinned_inputs import warm
    warm()
    for file in sys.argv[1:]:
        p=here/file
        base=json.loads(p.read_bytes())
        q=base['request']
        EnemyAttacks._targets=targets
        RecalBattle.hurt=hurt
        try:
            newer=run_caster_stage(tables,q)
        finally:
            EnemyAttacks._targets=TARGETS
            RecalBattle.hurt=HURT
        print(json.dumps({'case':file,'original':stamp(base['result']),'with_protection':stamp(newer)}),flush=True)
        (here/f'protected-{p.stem}.json').write_text(json.dumps({'request':q,'result':newer}),encoding='utf8')
