"""Record the observable enemies around the late H5-1 firing line."""
from concurrent.futures import ProcessPoolExecutor
import json
import sys

from observed_timeline import E, L, M, S, T, W, MID_A2, MID_GUN, NORTH_GUN, SOUTH_GUN, WING, ENDING_MAGES, OPTIONS, ROUTE, install, RecalBattle, here, load, tables, warm


WATCH = {MID_A2, MID_GUN, NORTH_GUN, SOUTH_GUN, "w0-f11-a8-n0", *WING, *ENDING_MAGES}
CASTERS = {E, L, M, S, T, W}


def record(job):
    war, terrain, name = job
    q = load(ROUTE)
    q.update(battle_random_seed=war, map_random_seed=terrain)
    b = RecalBattle(tables, q)
    decisions = install(b, OPTIONS[name])
    old_tick = b.hostile.coroutines
    snapshots = []

    def observe():
        old_tick()
        if b.frame < 7200 or b.frame % 15:
            return
        enemies = {k: [round(e.row, 2), round(e.col, 2), round(e.hp / 2**32)] for k, e in b.live.items()
                   if k in WATCH and not e.cursor.hidden}
        actors = {k.split("_")[-1]: round(a.hp / 2**32) for k, a in b.operators.items() if k in CASTERS}
        snapshots.append((b.frame, enemies, actors))

    b.hostile.coroutines = observe
    d = b.run()
    (here / f"position-{war}-{terrain}-{name}.json").write_text(
        json.dumps(dict(result=d, snapshots=snapshots, decisions=decisions)), encoding="utf8")
    return war, name, d["through_frame"], d["kills"]


if __name__ == "__main__":
    jobs = [
        (1727549616, 1664913877), (296761114, 1452984730), (589476853, 1527080212),
        (61129363, 1190947731), (551317787, 2086239378), (499045565, 1816409424),
        (1361227615, 1311128542), (1402784213, 999166733),
    ]
    with ProcessPoolExecutor(max_workers=2, initializer=warm) as pool:
        for row in pool.map(record, [(war, terrain, name) for war, terrain in jobs for name in (sys.argv[1:] or ["fixed"])]):
            print(row, flush=True)
