"""GALLUS² 在弧光主图使用原有普攻、部署天赋和弹道。"""
from .animated_attack_clock import attack_interval
from .caster_catalog import GALLUS
from .caster_prefabs import caster_prefab_evidence
from .gallus_stage import GallusWeapon, card_buffs
from .recal_logos import LogosElements


def prepare_card(battle):
    battle.cards[GALLUS]["deployment_slots"] = battle.tables.placement(GALLUS)["_occupiedRemainingCharacterCnt"]
    evidence = caster_prefab_evidence(battle.tables, GALLUS, None)
    battle.log("gallus_card_buffs", operator_id=GALLUS, buffs=card_buffs(evidence, True))


class ArclightGallus(GallusWeapon):
    def __init__(self, battle, actor):
        self.battle, self.actor = battle, actor
        self.mount_notes = set()
        super().__init__(battle.tables, actor.card, battle.rows, battle.cols)
        if battle.logos is None:
            battle.logos = LogosElements(battle)
        tile = battle.tiles[actor.row, actor.col]
        self.enter(battle.frame, dict(actor.place, tile_z=tile["position"]["z"]-tile["locate_height_offset"]))

    def record(self, frame, kind, **fields):
        self.battle.log(kind, operator_id=GALLUS, **fields)

    def choose_target(self, frame, mode):
        if hasattr(self.battle,"stunned") and self.battle.stunned(self.actor):
            return None
        rows = self.battle.targets(self.actor, self.cells)
        if not rows:
            return None
        target = rows[0]
        if mode == "Talent":
            source = self.place["frame"]
            states = self.battle.logos.receivers
            target = next((e for e in rows if e.id not in states or source not in states[e.id].resistance_marks), target)
        return dict(id=target.id, row=target.row, col=target.col)

    def flight_target(self, key, frame, born):
        target = self.battle.live.get(key)
        if target and not target.cursor.hidden:
            return dict(row=target.row, col=target.col, tile_z=getattr(target,"tile_z",0))

    def release_target(self, key, frame):
        row = self.flight_target(key, frame, frame)
        if row is None:
            return None
        target = self.battle.live[key]

        def note(rule):
            if (key, rule) not in self.mount_notes:
                self.mount_notes.add((key, rule))
                self.battle.log("rule_applied", operator_id=GALLUS, target=key, rule=rule)

        return dict(row, prefab=target.prefab, airborne=target.airborne, receiver_mount_rule=note)

    def impact(self, frame, shot):
        target = self.battle.live[shot["target"]]
        if not target.hp_locked:
            self.apply_mark(frame, shot, self.battle.logos.receiver(target))
        power = self.battle.attack(self.actor) if self.actor.alive else shot["attack"]
        self.battle.arts(self.actor, target, power, kind="gallus_hit")

    def objects(self):
        if self.actor.alive:
            self.interval = attack_interval(self.card["panel_attributes"]["baseAttackTime"],
                                            self.battle.attack_speed(self.actor))
        self.tick(self.battle.frame)

    def coroutines(self):
        if self.pending:
            self.attack = self.battle.attack(self.actor)
            self.release(self.battle.frame)

    def press(self):
        self.record(self.battle.frame, "skill_rejected", reason="no_skill")

    def close(self):
        self.leave(self.battle.frame)
