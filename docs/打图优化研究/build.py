"""从分析结果制作可脱机浏览的研究页。"""

import json

from extract import h, here, read


def build():
    matrix = read(here / "matrix.json.gz")
    options = {}
    for item in read(here / "race.json")["trials"]:
        key = item["key"]
        x = matrix[key]
        subset = [r for k, r in x["rows"].items() if k.split(".")[0].isdigit()]
        flags = [[z[0] for z in r] for r in subset]
        assert [sum(col) for col in zip(*flags)] == item["gold"]
        arms = []
        for i, name in enumerate(x["names"]):
            rescued = sum(not row[0] and row[i] for row in flags)
            harmed = sum(row[0] and not row[i] for row in flags)
            arms.append(
                [name, item["gold"][i], rescued, harmed, sum(r[i][4] != "observed" for r in subset)]
            )
        options[key] = {
            "n": len(flags),
            "start": x["start"],
            "arms": arms,
            "idea": read(h / "segments" / f"{key}.plan")["idea"],
        }
    obj = {
        "cases": options,
        "jitter": read(here / "audit.json")["jitter"],
        "timing": read(here / "timing.json"),
        "mine": read(here / "mine.json"),
        "probe": read(here / "probe.json"),
    }
    data = json.dumps(obj, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    doc = (here / "view.template").read_text(encoding="utf-8-sig").replace("/*DATA*/", data)
    (here / "打图优化.html").write_text(doc, encoding="utf8")


if __name__ == "__main__":
    build()
