"""按保存的两张原图、所有手和所有延迟组，从 F0 核对换行规范化前的回执。"""

import argparse
from pathlib import Path

from reproduce import reproduce
from tools.eval_seeds import write_json

HERE = Path(__file__).resolve().parent


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("out", type=Path)
    cli.add_argument("--workers", type=int, default=3)
    args = cli.parse_args()
    if not __debug__:
        raise RuntimeError("请启用断言")
    args.out.mkdir(parents=True, exist_ok=False)
    for code in ("H5-1", "CV-EX-7"):
        data = reproduce(HERE / "timing" / code / "delay-runs.json.gz", args.workers)
        write_json(args.out / (code + ".json"), data)


if __name__ == "__main__":
    main()
