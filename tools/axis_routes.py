"""从已装载关卡提取逐敌路线和分批任务，回放结果始终按实例核对。"""

from collections import defaultdict
from dataclasses import dataclass
from math import ceil

from tools.axis_document import coord as position

from .placement_prior import BattleMap, enemy_range, health_pools


@dataclass(frozen=True)
class Threat:
    key: str
    enemy: str
    name: str
    group: tuple
    route: str
    ground: bool
    entry: tuple
    goal: tuple
    path: tuple
    hp: float
    res: float
    level: str
    ranged: bool
    life: int
    weight: float
    pools: int = 1

    @property
    def total_hp(self):
        return self.hp * self.pools

    @property
    def due(self):
        return self.path[-1][2] if self.path else None

    def description(self):
        return dict(
            instance=self.key,
            enemy=self.enemy,
            name=self.name,
            route=self.route,
            wave=self.group[0],
            fragment=self.group[1],
            entry=position(*self.entry),
            goal=position(*self.goal),
            ground=self.ground,
            hp=self.hp,
            health_pools=self.pools,
            total_hp=self.total_hp,
            res=self.res,
            level=self.level,
            ranged=self.ranged,
            life=self.life,
            pressure=round(self.weight, 3),
            born_est=round(self.path[0][1]) if self.path else None,
            exit_est=ceil(self.due) if self.due is not None else None,
        )


def threats(board: BattleMap):
    result = []
    for route in board.routes:
        for spawn in route.spawns:
            data = board.enemies[spawn.enemy]
            attrs = data["attributes"]
            hp = attrs["maxHp"]["m_value"]
            res = attrs["magicResistance"]["m_value"]
            ranged = enemy_range(data) > 0
            pools = health_pools(spawn.enemy, data)
            level = data["levelType"]["m_value"] if data["levelType"]["m_defined"] else "NORMAL"
            life = (
                int(data["lifePointReduce"]["m_value"])
                if data.get("lifePointReduce", {}).get("m_defined")
                else 1
            )
            # 估算需要的法伤和在场危险程度，仅用于排查先后。保留原始 HP、抗性和扣血数。
            weight = (
                hp
                * pools
                / max(0.1, 1 - res / 100)
                * max(1, life)
                * (1 + 0.25 * ranged + 0.5 * (level in ("ELITE", "BOSS")))
            )
            result.append(
                Threat(
                    spawn.instance,
                    spawn.enemy,
                    data["name"]["m_value"],
                    (*spawn.order[:2], route.name, spawn.enemy),
                    route.name,
                    route.ground,
                    route.entry,
                    route.goal,
                    tuple(board.trajectories.get(spawn.instance, ())),
                    hp,
                    res,
                    level,
                    ranged,
                    life,
                    weight,
                    pools,
                )
            )
    if not result or len({t.key for t in result}) != len(result):
        raise ValueError("缺少唯一出兵实例，无法按路线分工")
    return sorted(result, key=lambda t: (t.group[:2], t.path[0][1] if t.path else float("inf"), t.key))


def passage(tasks):
    """按波次、片段、路线和敌人拆分，保留未走到、无法估时和条件刷怪的区别。"""
    groups = defaultdict(list)
    for t in tasks:
        groups[t.group].append(t)
    batches = []
    for (wave, frag, route, enemy), members in groups.items():
        t = members[0]
        due = [ceil(u.due) for u in members if u.due is not None]
        batches.append(
            dict(
                wave=wave,
                fragment=frag,
                route=route,
                enemy=enemy,
                name=t.name,
                entry=position(*t.entry),
                goal=position(*t.goal),
                instances=[u.key for u in members],
                first_exit_est=min(due, default=None),
                last_exit_est=max(due, default=None),
                pressure=round(sum(u.weight for u in members), 3),
                ranged=t.ranged,
                health_pools=t.pools,
                total_hp=sum(u.total_hp for u in members),
                level=t.level,
                ground=t.ground,
            )
        )
    return batches


def account(groups, row):
    killed = row.get("killed_at") or {}
    leaks = {e["instance"]: e for e in row.get("leaks", ())}
    results = []
    for batch in groups:
        keys = batch["instances"]
        results.append(
            dict(
                killed=[k for k in keys if k in killed],
                escaped=[k for k in keys if k in leaks],
                pending=[k for k in keys if k not in killed and k not in leaks],
            )
        )
    return results
