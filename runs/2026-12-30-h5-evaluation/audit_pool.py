"""复查内置关每个默认配置的选人入口，不把名册当作已经能生成动作的证明。"""

import json
from pathlib import Path
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor

HOME = Path(__file__).resolve().parent
ROOT = HOME.parents[1]
sys.path.insert(0, str(ROOT))
from tools.axis_draft import BattleMap, default_pool, MODEL, stations, threats
from tools.axis_compare import read_report
from tools.axis_revision import solver_revision
from tools.eval_seeds import read_json, write_json
from tools.rolling_checkpoints import engine_revision


def check(stage):
    board = BattleMap(stage, {})
    tasks = threats(board)
    model = read_json(MODEL)["placement"]
    rows = []
    for pick in default_pool(stage):
        offset = len(board.notes)
        bank = stations(board, tasks, pick, model)
        rows.append(dict(pick=pick, eligible=len(bank), notes=board.notes[offset:]))
    return dict(stage=stage, rows=rows)


def main():
    sources = sorted((HOME.parent / "2026-12-29-axis-solver/holdout").glob("*/runs.json.gz"))
    stages = [read_report(p)["batches"]["baseline"]["stage_id"] for p in sources]
    with ProcessPoolExecutor(max_workers=6) as pool:
        data = list(pool.map(check, stages))
    misses = Counter(
        (r["pick"]["operator_id"], r["pick"]["skill"]) for d in data for r in d["rows"] if not r["eligible"]
    )
    print(len(stages), sum(len(d["rows"]) for d in data), sum(misses.values()), misses)
    path = HOME / sys.argv[1]
    assert not path.exists()
    write_json(path, dict(engine=engine_revision(), solver=solver_revision(), stages=data))


if __name__ == "__main__":
    main()
