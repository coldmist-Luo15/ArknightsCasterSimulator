"""Extract Ebenholz's ordinary combat clips from both skins in the pinned release."""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from arkengine.animation_assets import read_skin_actions
from arkengine.opening_scene import PinnedTables


def extract():
    tables = PinnedTables()
    key = "char_4046_ebnhlz"
    actions = ("Born", "Attack", tables.mystic_attack(key)["_chargeAnimKey"])
    cases = {"default": ("chararts", "defaultskin"), "boc#6": ("skinpack", key + "_boc#6")}
    skins = {name: read_skin_actions(tables, f"{bundle}/{key}.ab", skin, actions)
             for name, (bundle, skin) in cases.items()}
    return dict(source=tables.source, operator_id=key, skins=skins)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    output = parser.parse_args().output
    data = json.dumps(extract(), ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    if output:
        output.write_text(data, encoding="utf-8")
    else:
        print(data, end="")
