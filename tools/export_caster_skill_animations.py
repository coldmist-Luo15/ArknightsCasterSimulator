"""Export the verified skill-controller/ability/skin track bindings for the target roster."""
import argparse
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from arkengine.caster_skill_animations import collect_skill_animations
from arkengine.opening_scene import PinnedTables

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,required=True)
    dest=parser.parse_args().output
    result=collect_skill_animations(PinnedTables())
    dest.parent.mkdir(parents=True,exist_ok=True)
    dest.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    print(json.dumps(result["summary"],ensure_ascii=False))
