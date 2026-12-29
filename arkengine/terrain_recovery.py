"""Ordinary healing runes. HP regeneration uses the same FP period as Entity._UpdateHpRecovery."""

from .damage import HP_EPSILON
from .fixed import ONE, mul
from .skill_recovery import RecoveryTimer, _divide
from .volley_damage import _raw_f32


def healing_ratio(tile):
    if tile.get("tileKey") != "tile_healing" or tile.get("effects") or tile.get("playerSideMask") != "ALL":
        return None
    fields = tile.get("blackboard") or ()
    if len(fields) != 1:
        return None
    entry = fields[0]
    value = entry.get("value")
    if (
        entry.get("key") != "HP_RECOVERY_PER_SEC_BY_MAX_HP_RATIO"
        or entry.get("valueStr")
        or type(value) not in (float, int)
        or not 0 < value <= 1
    ):
        return None
    return _raw_f32(value)


def rune_tiles(scene):
    data = scene.level["mapData"]
    rates = {i: v for i, tile in enumerate(data["tiles"]) if (v := healing_ratio(tile)) is not None}
    if not rates:
        return {}
    return {
        (r, c): rates[i] for r, row in enumerate(reversed(data["map"])) for c, i in enumerate(row) if i in rates
    }


def advance_runes(battle, frame):
    # Recovery is an attribute of the live unit, not an allied healing packet.
    # Advancing through full HP preserves the fractional period, without banking HP.
    for uid, unit in battle.units.items():
        p = unit["placement"]
        cell = p["row"], p["col"]
        ratio = battle.healing_tiles.get(cell)
        if ratio is None:
            unit.pop("rune_timer", None)
            continue
        if frame <= p["frame"] or unit["hp"] <= HP_EPSILON:
            continue
        maximum = unit["maximum"]
        period = _divide(ONE, mul(maximum, ratio))
        timer = unit.get("rune_timer")
        if timer is None:
            timer = unit["rune_timer"] = RecoveryTimer(period)
        elif timer.period != period:
            timer.change_period(period)
        ticks = timer.advance(battle.step)
        gain = min(ticks * ONE, maximum - unit["hp"])
        if gain <= 0:
            continue
        unit["hp"] += gain
        w = battle.world
        if uid == battle.uid:
            w.hp = unit["hp"]
        if w.incoming and uid in w.incoming.units:
            w.incoming.units[uid]["hp"] = unit["hp"]
        w.note_mount(uid, frame, "tile_hp_recovery_before_incoming")
        battle.log(
            "tile_hp_recovery",
            frame,
            target=uid,
            position=cell,
            maximum_q32=maximum,
            restored_q32=gain,
            hp_after_q32=unit["hp"],
        )
