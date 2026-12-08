"""将滞空焦点所选指标在关卡装载时写入对应的格子、波次、敌人和部署规则。"""
from collections import defaultdict
from copy import deepcopy
from dataclasses import dataclass, field
import re

from .recal_scene import ATTRIBUTE, RecalRules, modified

COST_CLASSES = {"skill_cost_slow_7": ("CASTER","SNIPER"), "skill_cost_slow_8": ("SPECIAL","SUPPORT")}
DEPLOY_CLASSES = {"char_deploy_losthp": "WARRIOR", "char_deploy_stun": "TANK",
                  "char_deploy_attribute_add_1": "MEDIC", "char_deploy_attribute_add_2": "PIONEER"}
IMMUNITIES = {"stunimmue":"stunImmune", "frozenimmue":"frozenImmune", "silenceimmue":"silenceImmune"}


@dataclass
class ArclightRules(RecalRules):
    scoring: dict = field(default_factory=dict)
    cost_classes: dict = field(default_factory=dict)
    attack_speed_add: float = 0
    respawn_scale: float = 1
    extra_cost: int = 0
    highland_attack: float = 0
    lowland_hp: float = 0
    received: dict = field(default_factory=dict)
    deploy_class_effects: dict = field(default_factory=dict)

    def prepare_panel(self, operator_id, profession, panel):
        result = panel.copy()
        for key, scale in self.cost_classes.items():
            if "cost" in result and profession in COST_CLASSES[key]:
                result["cost"] *= scale
        if "respawnTime" in result:
            result["respawnTime"] *= self.respawn_scale
        if "attackSpeed" in result:
            result["attackSpeed"] += self.attack_speed_add
        return result


def coordinates(locations):
    for item in locations.split("|"):
        row, col = re.fullmatch(r"\((\d+),(\d+)\)", item).groups()
        yield int(row),int(col)


def edit_tiles(level, locations, edit):
    data = level["mapData"]
    for row, col in coordinates(locations):
        grid_row = data["map"][-1-row]
        # Tile definitions are shared by index. Only replace these coordinates.
        tile = deepcopy(data["tiles"][grid_row[col]])
        edit(tile)
        grid_row[col] = len(data["tiles"])
        data["tiles"].append(tile)


def apply_enemy_effect(key, b, unit, buffs, mods):
    if key in ("enemy_attribute_add", "enemy_attribute_additive_mul"):
        for k, v in b.items():
            if k!="enemy":
                mods[ATTRIBUTE[k]].append((key.removeprefix("enemy_attribute_"),v))
    elif key=="enemy_weight_add":
        mods["massLevel"].append(("add",b["value"]))
    elif key=="enemy_attackradius_mul":
        unit["rangeRadius"]["m_value"] *= b["scale"]
    elif key in ("enemy_talent_blackb_mul", "enemy_talent_blackb_add"):
        talent = {r["key"]:r for r in unit["talentBlackboard"]}
        for k,v in b.items():
            if k!="enemy":
                row = talent[k]
                row["value"] = row["value"]*v if key.endswith("_mul") else row["value"]+v
    elif key=="enemy_dynamic_ability_new":
        ability=b["key"]
        buffs[ability]=b
        if ability!="invisible":
            unit["attributes"][IMMUNITIES[ability]] = dict(m_defined=True,m_value=True)
    elif key=="enemy_abnormal_immune" and b.get("sleeping")==1:
        unit["attributes"]["sleepImmune"] = dict(m_defined=True,m_value=True)
    else:
        raise ValueError(f"弧光敌方指标没有处理 {key}")


def apply_environment(rules, rune, board):
    key = board["key"]
    if key.startswith("enemy_damage_scale["):
        kind = {"enemy_damage_scale[phy][additive]":"physical",
                "enemy_damage_scale[mag][additive]":"arts"}[key]
        rules.received[kind] = rules.received.get(kind,1.)+board["damage_scale"]
    elif key=="character_extra_cost":
        rules.extra_cost = int(board["cost"])
    elif key=="attr_common_global_buff[all_ally]":
        if "max_hp" in board:
            rules.lowland_hp += board["max_hp"]
        else:
            rules.highland_attack += board["atk"]
    elif rune in DEPLOY_CLASSES:
        rules.deploy_class_effects[DEPLOY_CLASSES[rune]] = board
    else:
        raise ValueError(f"弧光环境指标没有处理 {rune}/{key}")


def apply_runes(level, enemies, chosen, score):
    rules = ArclightRules(score["score"],tuple(n["rune"] for n in chosen),scoring=score)
    rules.enemy_buffs = {k:{} for k in enemies}
    modifiers = {k:defaultdict(list) for k in enemies}
    replacements = {}
    opts = level["options"]
    for node in chosen:
        rune = node["rune"]
        for effect in node["effects"]:
            k, b = effect["key"], effect["board"]
            if k.startswith("enemy_"):
                targets = b["enemy"].split("|") if "enemy" in b else enemies
                for uid in targets:
                    apply_enemy_effect(k,b,enemies[uid],rules.enemy_buffs[uid],modifiers[uid])
            elif k=="env_gbuff_new_with_verify":
                apply_environment(rules,rune,b)
            elif k=="char_attribute_add":
                rules.attack_speed_add += b["attack_speed"]
            elif k=="char_cost_mul":
                rules.cost_classes[rune] = b["scale"]
            elif k=="char_respawntime_mul":
                rules.respawn_scale *= b["scale"]
            elif k=="global_cost_recovery_mul":
                opts["costIncreaseTime"] *= b["scale"]
            elif k=="global_squad_num_limit":
                rules.squad_limit = int(b["value"])
            elif k=="global_placable_char_num_add":
                opts["characterLimit"] += int(b["value"])
            elif k=="global_lifepoint":
                opts["maxLifePoint"] = int(b["value"])
            elif k=="level_hidden_group_enable":
                rules.enabled_groups.add(b["key"])
            elif k=="level_enemy_replace":
                replacements[b["key"]] = b["value"]
            elif k=="global_forbid_location":
                # LForbidLocation.PreprocessLevelData appends to tilesDisallowToLocate.
                prior=level["tilesDisallowToLocate"] or []
                level["tilesDisallowToLocate"]=[*prior,*(dict(row=r,col=c) for r,c in coordinates(b["location"]))]
            elif k=="map_tile_blackb_assign":
                def update_plate(tile):
                    row, = (v for v in tile["blackboard"] if v["key"]=="activate_block_cnt")
                    row["value"] = b["activate_block_cnt"]
                edit_tiles(level,b["location"],update_plate)
            else:
                raise ValueError(f"弧光指标没有处理 {rune}/{k}")
    for uid, attrs in modifiers.items():
        for name, mods in attrs.items():
            row=enemies[uid]["attributes"][name]
            # A missing base RES is zero (notably cbrush). A rune can define it.
            if not row["m_defined"] and name!="magicResistance":
                raise ValueError(f"未装载敌方属性 {uid}/{name}")
            row.update(m_defined=True,m_value=modified(row["m_value"] if row["m_defined"] else 0,mods))
    for wave in level["waves"]:
        for fragment in wave["fragments"]:
            for a in fragment["actions"]:
                if a["hiddenGroup"] in rules.enabled_groups:
                    a["hiddenGroup"] = None
                if a["actionType"]=="SPAWN":
                    a["key"] = replacements.get(a["key"],a["key"])
    return rules
