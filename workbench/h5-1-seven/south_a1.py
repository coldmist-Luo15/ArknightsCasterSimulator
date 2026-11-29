"""Find which inputs leave the two southern A1 drones without coverage."""
import argparse
from collections import defaultdict
import json

from experiment_rows import run_rows
from logos_damage_response import evaluate
from observed_timeline import E, J, L, M, S, T, W, cast, here, price, put, ready
from replay_southern_policy import MID, SOUTH, WING
from tools.run_caster_seeds import trial_seeds
from wolf_middle import WolfMiddle


class SouthA1(WolfMiddle):
    def __init__(self, mode):
        super().__init__("hold-long")
        self.south_mode = mode
        self.battle = None
        self.first_south_cast = False
        self.south_fire = False
        self.south_logos = False

    def __call__(self, battle, act, stats):
        self.battle = battle
        f = battle.frame
        eye = battle.operators.get(E)
        if (self.south_mode == "a1-pair" and 8708 <= f <= 8960
                and not self.first_south_cast and not self.eye_early):
            if eye and ready(eye, f):
                targets = {e.id for e in battle.targets(eye, eye.handler.skill_cells)}
                incoming = any(
                    0 < impact - f <= 40 and center == (eye.row, eye.col)
                    for impact, _, center, _, _ in battle.hostile.shells
                )
                if WING <= targets or ((incoming or f >= 8900) and targets & (WING | {MID, SOUTH})):
                    act(cast(f, E))
                    self.first_south_cast = True
                    stats["a1-pair"] = f
        if self.south_mode in ("a1-logos", "a1-logos-flex") and 9430 <= f <= 10090:
            self.cover_a1_with_logos(battle, act, stats)

        if f in (8708, 8790, 8940, 9077, 9250, 9430, 9520, 9576, 9700, 9860, 10050):
            enemies = [
                [uid, round(enemy.hp / 2**32), round(enemy.row, 2), round(enemy.col, 2)]
                for uid in sorted(WING | {MID, SOUTH})
                if (enemy := battle.live.get(uid)) and not enemy.cursor.hidden
            ]
            people = {
                uid: [round(a.hp / 2**32), getattr(a.handler, "active", None)]
                for uid in (E, L, M, S, T, W) if (a := battle.operators.get(uid))
            }
            stats[f"south-{f}"] = [enemies, people, battle.ready_at[L], battle.dp]

        if self.south_mode == "a1-pair":
            # The base scheduler uses this return value to suppress its automatic fire.
            return super().__call__(battle, act, stats) or (8708 <= f < 8900 or self.first_south_cast)
        return super().__call__(battle, act, stats)

    def cover_a1_with_logos(self, battle, act, stats):
        f = battle.frame
        logo = battle.operators.get(L)
        if self.south_logos:
            if logo and not self.south_fire and ready(logo, f):
                targets = battle.targets(logo, logo.handler.skill_cells)
                if targets and (targets[0].id in WING or f >= 9850):
                    act(cast(f, L))
                    self.south_fire = True
                    stats["a1-logos-cast"] = [f, targets[0].id]
            return
        if (f >= 9576 or logo or battle.ready_at[L] > f or battle.dp < price(battle, L)
                or (2, 5) in battle.occupied()):
            return
        gun = battle.live.get(MID)
        if gun is not None and (self.south_mode != "a1-logos-flex" or gun.hp > 5500 * 2**32):
            return
        if sum(a.uid != J for a in battle.operators.values()) >= battle.scene.level["options"]["characterLimit"]:
            return
        if not any(e.id in WING and not e.cursor.hidden and 4.0 <= e.col <= 7.3
                   and e.hp >= 4000 * 2**32 for e in battle.live.values()):
            return
        battle.actions[9576] = [a for a in battle.actions[9576] if a["operator_id"] not in (M, L)]
        self.screen = True
        self.owns_late_logos = True
        self.south_logos = True
        act(put(f, L, "C6", "r"))
        stats["a1-logos-return"] = f

    def diagnosis(self):
        if self.battle is None:
            return {}
        damage = defaultdict(lambda: defaultdict(float))
        changes = []
        wolves = []
        for e in self.battle.events:
            f, kind = e["frame"], e["kind"]
            if f < 8150:
                continue
            uid, source, target = e.get("operator_id"), e.get("source"), e.get("target")
            if target in WING and "damage" in e and uid:
                damage[target][kind] += e["damage"]
            if kind in ("wolf_acquired", "wolf_attachment") and f >= 9030:
                wolves.append([f, kind, e["wolf"], target])
            if (kind in ("skill_pressed", "operator_defeated", "withdraw", "deploy", "skill_rejected") and uid in (E, L, M, S, T, W)
                    or kind in ("artillery_mark", "artillery_detonation") and source in (MID, SOUTH)
                    or kind in ("enemy_killed", "enemy_escaped") and target in (WING | {MID, SOUTH})):
                changes.append([f, kind, uid, source, target, e.get("hp")])
        return {
            "damage": {target: {k: round(v) for k, v in detail.items()} for target, detail in damage.items()},
            "events": changes,
            "wolves": wolves,
        }


def play(job):
    policy = SouthA1(job[0])
    row = evaluate(job, policy)
    row["south"] = policy.diagnosis()
    return row


def seed_pairs():
    rows = [json.loads(line) for line in (here / "wolf-middle-291129.jsonl").read_bytes().splitlines()]
    return [(r["battle"], r["map"]) for r in rows
            if r["i"] == "wolf-hold-long" and "wolf-gate-7045" in r["hp"]]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument("--sample-seed", type=int)
    parser.add_argument("--trials", type=int, default=96)
    parser.add_argument("--output", required=True)
    parser.add_argument("policies", nargs="+", choices=("a1-control", "a1-pair", "a1-logos", "a1-logos-flex"))
    args = parser.parse_args()
    if args.sample_seed is not None:
        pairs = list(trial_seeds(args.trials, args.sample_seed))
    else:
        pairs = seed_pairs()
    jobs = [(rule, "sample", seed, terrain) for seed, terrain in pairs for rule in args.policies]
    run_rows(here / args.output, play, jobs, args.workers)


if __name__ == "__main__":
    main()
