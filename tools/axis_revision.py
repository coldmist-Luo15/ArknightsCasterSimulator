"""区分仿真机制与求解器的版本。便携面板沿用同一份源码摘要。"""

import json
import sys
from hashlib import sha256
from pathlib import Path

from tools.rolling_checkpoints import source_digest

ROOT = Path(__file__).resolve().parents[1]


def solver_sources(root=ROOT):
    other = (
        "eval_seeds",
        "seed_simulation",
        "run_caster_seeds",
        "placement_prior",
        "placement_geometry",
        "light_model",
        "caster_damage_benchmark",
        "threat_audit",
        "diagnose_replay",
        "rolling_checkpoints",
    )
    files = [root / "tools" / (name + ".py") for name in other]
    files.extend(
        p
        for p in (root / "tools").glob("axis_*.py")
        if not p.name.endswith("_ui.py") and p.stem not in ("axis_panel", "axis_library")
    )
    files.extend(
        root / "skills/arknights-timeline/scripts" / name
        for name in ("stage_brief.py", "stage_plans.py", "route_coverage.py")
    )
    files.extend(root / "mechanics" / name for name in ("prior_model.json", "caster-damage-baseline.json"))
    return {p.relative_to(root).as_posix(): source_digest(p) for p in sorted(files)}


def solver_revision():
    sources = (
        json.loads((ROOT / "solver-sources.json").read_bytes())
        if getattr(sys, "frozen", False)
        else solver_sources()
    )
    return sha256(json.dumps(sources, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
