"""炎狱炎熔的首次部署和全图术师光环，作用于部署当时的实际技力槽。"""
from .caster_catalog import PURGATORY, resolve_caster_loadout
from .elemental_casters import _board
from .skill_recovery import NaturalSkillPoints, deploy_skill


class PurgatoryAura:
    @classmethod
    def from_squad(cls, tables, squad):
        donor = next((p for p in squad if p["operator_id"] == PURGATORY), None)
        if donor is None:
            return None
        params = {k:donor[k] for k in ("elite","level","potential","module","module_level") if k in donor}
        return cls(tables, resolve_caster_loadout(tables, PURGATORY, 1, **params))

    def __init__(self, tables, card):
        talent = _board(card, 0, "1")
        self.self_sp = int(talent.get("lava2_t_1[self].sp", 0))
        self.ally_sp = int(talent.get("lava2_t_1[ally].sp", 0))
        self.casters = {uid for uid, unit in tables.read("excel/character_table.json").items()
                        if unit["profession"] == "CASTER"}
        self.first_deployed = False
        self.contacts = set()

    def update(self, placements, grant):
        donor = placements.get(PURGATORY)
        if donor is None:
            self.contacts.clear()
            return
        if not self.first_deployed:
            self.first_deployed = True
            if self.self_sp:
                grant(PURGATORY, self.self_sp, "first_deployment")
        contacts = set()
        for uid, place in placements.items():
            if uid == PURGATORY or uid not in self.casters:
                continue
            contact = donor["frame"], uid, place["frame"]
            contacts.add(contact)
            if self.ally_sp and contact not in self.contacts:
                grant(uid, self.ally_sp, "caster_deployment")
        self.contacts = contacts


def credit_sp(gauge, amount, blocked):
    before = gauge.points
    if not blocked:
        gauge.points = min(gauge.maximum, before+amount)
    return dict(sp_before=before, sp_after=gauge.points, granted=gauge.points-before, blocked=blocked)


def support_gauge(tables, card, frame):
    """技力辅助位使用所选技能的容量和自然回复，攻击、受击与开技由其正式战斗入口调度。"""
    if not card["skill_id"]:
        return None
    if card.get("skill_level") is None:
        unit = tables.read("excel/character_table.json")[card["operator_id"]]
        binding = unit["skills"][card["skill"]-1]
        upgrades = [*unit["allSkillLvlup"], *(binding["levelUpCostCond"] or ())]
        rank = card["elite"], card["level"]
        level = 1+sum(rank >= (int(s["unlockCond"]["phase"][-1]), s["unlockCond"]["level"]) for s in upgrades)
        card = dict(card, skill_level=level)
    replay, _ = deploy_skill(tables, card, frame)
    if replay:
        return replay.state
    sp = tables.read("excel/skill_table.json")[card["skill_id"]]["levels"][card["skill_level"]-1]["spData"]
    if sp["spCost"] > 0 and sp["spType"] in ("INCREASE_WHEN_ATTACK","INCREASE_WHEN_TAKEN_DAMAGE"):
        capacity = sp["spCost"]*max(1, sp["maxChargeTime"])
        return NaturalSkillPoints(min(sp["initSp"], capacity), sp["spCost"], capacity, None)
    return None
