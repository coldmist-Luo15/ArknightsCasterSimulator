import json

import numpy as np
from extract import g, h, here
from predict import records


def scan(paths):
    rows = [(x, y) for p in paths for x, y in records(p)]
    report = {}
    for f in [6476, 6850, 7058, 7200, 7350, 7450, 7498, 7520, 7535, 7582, 7650, 7800, 8405]:
        mat = np.array(
            [
                (
                    sum(
                        t <= f and k.startswith(("w0-f8-a2-", "w0-f8-a5-"))
                        for k, t in r["killed_at"].items()
                    ),
                    y,
                )
                for r, y in rows
                if r["through_frame"] > f
                and not any(e[0] <= f for e in r["defeated"] + r["failed_inputs"])
            ]
        )
        pos = mat[mat[:, 1] == 1, 0]
        neg = mat[mat[:, 1] == 0, 0]
        diff = pos[:, None] - neg
        report[f] = [
            len(mat),
            len(pos),
            round(float(((diff > 0) + 0.5 * (diff == 0)).mean()), 4),
            int(sum(mat[:, 0] <= 1)),
            int(sum(pos <= 1)),
        ]
    return report


out = {
    "R06": scan(
        [
            p
            for p in (g / "checks").glob("R06-train-*-detail.json")
            if int(p.name.split("-")[2]) >= 9600000
        ]
    ),
    "S02": scan(sorted((h / "checks").glob("S02-train-*-detail.json"))),
}
print(out)
(here / "timing.json").write_text(json.dumps(out, indent=2), encoding="utf8")
