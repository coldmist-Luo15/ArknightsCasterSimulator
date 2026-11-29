"""Local regression against two stationary Frost receivers and the existing S2 pulse clock."""
import json
from pathlib import Path
from types import SimpleNamespace

from opening_search import STAGE, APHRIS, PinnedTables, OpeningScene, _raw_f32
from damage import card_and_evidence
from arkengine.damage import ordinary_arts_hit
from arkengine.eyja_aura import FlameBreath
from arkengine.caster_catalog import resolve_caster_loadout
from arkengine.fixed import mul, ONE
from arkengine.recal_aphris import AphrisCombat


class Board:
    def __init__(self, tables, scene, slot, direction):
        self.tables, self.scene = tables, scene
        self.frame = 1981
        card, _ = card_and_evidence(tables, slot)
        card = dict(card, panel_attributes=dict(card["panel_attributes"], atk=card["panel_attributes"]["atk"] * .7))
        place = dict(operator_id=APHRIS, frame=self.frame, row=4, col=4, direction=direction)
        self.actor = SimpleNamespace(uid=APHRIS, card=card, row=4, col=4, place=place, alive=True)
        eyja = "char_180_amgoat"
        self.ally = SimpleNamespace(uid=eyja, row=4, col=6, alive=True,
            place=dict(operator_id=eyja, frame=501, row=4, col=6, direction="UP"))
        self.operators = {APHRIS: self.actor, eyja: self.ally}
        self.aura = FlameBreath.from_card(tables, resolve_caster_loadout(tables, eyja, 3, "X"))
        self.enemies, self.events = [], []
        self.dp = 9
        self.combat = AphrisCombat(self, self.actor)

    def add(self, key, row, col, hp):
        self.enemies.append(SimpleNamespace(id=key, row=row, col=col, alive=True, hp=_raw_f32(hp)))

    def targets(self, actor, cells, *, tile_only):
        return [e for e in self.enemies if e.alive and (e.row, e.col) in cells]

    def sp_rate(self, actor):
        return 1

    def attack_speed(self, actor):
        return actor.card["panel_attributes"]["attackSpeed"] * .5

    def attack(self, actor, bonus):
        aura = self.aura.bonus("CASTER", owner_on_field=True)
        return mul(_raw_f32(actor.card["panel_attributes"]["atk"]), ONE + _raw_f32(bonus) + aura)

    def arts(self, actor, target, attack, *, scale_raw, kind):
        hit = ordinary_arts_hit(attack_raw=mul(attack, scale_raw), resistance_raw=30 * ONE,
            fixed_res_penetration_raw=_raw_f32(self.combat.penetration_at(actor)), hp_raw=target.hp)
        target.alive, target.hp = hit.alive_after, hit.hp_after_raw
        self.log(kind, target=target.id, damage=hit.damage_raw / ONE)

    def slow(self, target, ratio, until):
        self.log("sluggish", target=target.id, ratio=ratio, until=until)

    def occupied(self):
        return {(u.row, u.col) for u in self.operators.values()}

    def log(self, kind, **fields):
        self.events.append(dict(frame=self.frame, kind=kind, **fields))


def main():
    t = PinnedTables()
    stage = t.read("excel/crisis_v2_table.json")["recalRuneData"]["seasons"]["recalRune_season_1"]["stages"][STAGE]
    level = t.read("levels/" + stage["levelId"].lower() + ".json")
    scene = OpeningScene(stage, level, {}, [], {}, {}, t.source)
    expected = json.loads(Path(__file__).with_name("s3_plan.json").read_text(encoding="utf-8"))
    b = Board(t, scene, 3, "DOWN")
    # Keep the ally on the four-cell E-W segment. Its cell itself is never used by a relay.
    b.ally.row = b.ally.place["row"] = 2
    b.ally.col = b.ally.place["col"] = 5
    assert b.combat.penetration_at(b.ally) == 0
    for frame in range(1982, 4051):
        b.frame = frame
        if frame == 2622:
            for rid in ("2", "3"):
                tile = expected["frost"][rid]["tile"]
                b.add(rid, tile["row"], tile["col"], 58500)
        b.combat.objects()
        b.combat.coroutines()
        if frame == expected["press"]:
            b.combat.press()
        for r in expected["relays"]:
            if frame == r["frame"]:
                b.combat.relay(dict(r, kind="relay_deploy"))
    assert b.dp == 0 and len(b.combat.active_relay_cells()) == 3
    assert b.combat.penetration_at(b.ally) == 13
    for rid in ("2", "3"):
        events = [e for e in b.events if e["kind"] in ("beam_impact", "relay_extra_impact") and e["target"] == rid]
        assert (events[0]["frame"], events[-1]["frame"]) == tuple(expected["frost"][rid][k] for k in ("first_hit", "last_hit"))
        assert abs(sum(e["damage"] for e in events[:2]) - expected["frost"][rid]["damage_per_full_round"]) < .001
    assert b.combat.counter.remaining == 6
    assert all(not e.alive for e in b.enemies)
    b.combat.close()
    assert not b.combat.active_relay_cells() and b.combat.penetration_at(b.ally) == 0
    b = Board(t, scene, 2, "RIGHT")
    b.add("s2", 5, 6, 1000000)
    for f in range(1982, 3071):
        b.frame = f
        b.combat.objects()
        b.combat.coroutines()
        if f == 2800:
            b.combat.press()
    frames = [e["frame"] for e in b.events if e["kind"] == "channel_hit"]
    assert frames == list(range(2805, 3031, 15)), frames
    print("S3: 14发，F4042/F4046击破两架寒霜，余6发，友方法穿13。S2: F2805~3030共16次转向命中。")


if __name__ == "__main__":
    main()
