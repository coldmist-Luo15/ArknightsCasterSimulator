"""Compare Lappland's midgame and late-game wolf launch windows."""
import argparse
import json
from math import pi

from experiment_rows import run_rows
from observed_timeline import M, T, W, cast, here, ready
from arkengine.baked_mount import single
from arkengine.whitw_wolves import _nearest, _xy_step
from replay_southern_policy import MID, SOUTH, WING
from south_a1 import SouthA1, seed_pairs
from tools.run_caster_seeds import trial_seeds
from logos_damage_response import evaluate


def acquisition_positions(handler, frame):
    count = 1 + int(handler.board["attack@cnt"]) + int(handler.stage(frame + 45) == 3)
    positions = []
    for index in range(count):
        wolf = handler._spawn(index, handler.angle + 2 * pi * index / count)
        while wolf["clock"] > handler.step:
            wolf["clock"] -= handler.step
            wolf["speed"] = min(handler.straight["_finalSpeed"],
                                single(wolf["speed"] + single(handler.dt * handler.straight["_deltaSpeedPerSec"])))
            wolf["position"] = _xy_step(wolf["position"], wolf["direction"], wolf["speed"], handler.dt)
        positions.append(wolf["position"])
    return positions


def predict(battle, wolf, positions, lead):
    targets = []
    for enemy in battle.live.values():
        if enemy.cursor.hidden:
            continue
        row, col = enemy.previous
        targets.append(dict(id=enemy.id,
                            row=enemy.row + (enemy.row - row) * lead,
                            col=enemy.col + (enemy.col - col) * lead))
    return [_nearest(position, wolf.handler.origin, targets) for position in positions]


class AimWolves(SouthA1):
    def __init__(self, name):
        super().__init__("a1-control")
        self.name_wolf = name
        self.positions = None
        self.third_pending = False
        if name.startswith("second-"):
            self.second_wolf_delay = int(name.rsplit("-", 1)[1]) - 6642

    def prepare(self, request):
        request = super().prepare(request)
        if self.name_wolf == "observe-6717":
            request["end_frame"] = 6717
        if self.name_wolf.startswith("heading-"):
            heading = self.name_wolf.rsplit("-", 1)[1].upper()
            request["actions"] = [
                {**action, "direction": heading}
                if action["operator_id"] == W and action["frame"] == 3152 else action
                for action in request["actions"]
            ]
        return request

    def __call__(self, battle, act, stats):
        f = battle.frame
        wolf = battle.operators.get(W)
        aim_at_cannon = self.name_wolf.startswith("anchor-")
        if self.name_wolf == "observe-6717" and f in (6642, 6690, 6717):
            if wolf:
                stats[f"before-wolves-{f}"] = [
                    [enemy.id, round(enemy.row, 3), round(enemy.col, 3), round(enemy.hp / 2**32)]
                    for enemy in battle.live.values() if not enemy.cursor.hidden
                ]
                stats[f"before-wolves-{f}-crew"] = [
                    [actor.uid, round(actor.hp / 2**32)]
                    for actor in battle.operators.values()
                ]
        if f == 9030 and wolf and (aim_at_cannon or self.name_wolf.startswith("aim-")):
            gun = battle.live.get(MID)
            south = battle.live.get(SOUTH)
            guard_intact = M in battle.operators and T in battle.operators
            eligible = (south and not south.cursor.hidden and guard_intact
                        and (gun is None or gun.hp <= 7500 * 2**32)) if aim_at_cannon else any(
                            key in battle.live for key in WING)
            if eligible:
                planned = battle.actions[9031]
                battle.actions[9031] = [a for a in planned if a["operator_id"] != W]
                self.third_pending = len(planned) != len(battle.actions[9031])
        if self.third_pending and f >= 9031 and wolf and ready(wolf, f):
            if self.positions is None:
                self.positions = acquisition_positions(wolf.handler, f)
            if aim_at_cannon or (f - 9031) % 3 == 0:
                targets = predict(battle, wolf, self.positions, 45)
                hits = SOUTH in targets if aim_at_cannon else any(target in WING for target in targets)
                deadline = int(self.name_wolf.rsplit("-", 1)[1])
                gun = battle.live.get(MID)
                lost_cover = (M not in battle.operators or T not in battle.operators) if aim_at_cannon else (
                    f >= 9160 and gun and gun.hp > 9000 * 2**32)
                if hits or f >= deadline or lost_cover:
                    act(cast(f, W))
                    stats["third-wolf-aim"] = [f, targets]
                    self.third_pending = False
        return super().__call__(battle, act, stats)


def play(job):
    policy = AimWolves(job[0])
    row = evaluate(job, policy)
    row["south"] = policy.diagnosis()
    return row


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument("--sample-seed", type=int)
    parser.add_argument("--trials", type=int, default=96)
    parser.add_argument("--output", required=True)
    parser.add_argument("--skip-before-branch", action="store_true",
                        help="Run the reference once and reuse defeats before the first changed input")
    parser.add_argument("policies", nargs="+", choices=(
        "wolf-control", "second-6700", "second-6736", "second-6754", "second-6772",
        "aim-9240", "aim-9360", "aim-9480", "anchor-9180", "anchor-9260",
        "heading-up", "heading-down", "heading-right",
        "observe-6717",
    ))
    args = parser.parse_args()
    pairs = list(trial_seeds(args.trials, args.sample_seed)) if args.sample_seed is not None else seed_pairs()
    output = here / args.output
    earliest = {"heading": 3152, "second": 6642, "aim": 9031, "anchor": 9031}
    rules = args.policies
    if args.skip_before_branch:
        if "observe-6717" in rules:
            parser.error("--skip-before-branch only applies to full replays")
        run_rows(output, play, [("wolf-control", "sample", a, b) for a, b in pairs], args.workers)
        ref = {(r["battle"], r["map"]): r["frame"] for line in output.read_bytes().splitlines()
               if (r := json.loads(line))["i"] == "wolf-control"}
        rules = [name for name in rules if name != "wolf-control"]
        jobs = [(name, "sample", a, b) for a, b in pairs for name in rules
                if ref[a, b] >= earliest[name.split("-", 1)[0]]]
    else:
        jobs = [(name, "sample", a, b) for a, b in pairs for name in rules]
    run_rows(output, play, jobs, args.workers)
