"""国服 V079 涤墨主图。只从随包的地图、敌人和已核对的指标表构建本局。"""
from collections import defaultdict
from copy import deepcopy
from dataclasses import dataclass, field
from functools import cache
import json

from .arclight_contracts import select_tree
from .arclight_fields import bb
from .arclight_runes import coordinates, edit_tiles
from .arclight_scene import overlay
from .model_data import MODEL_DIR
from .opening_scene import OpeningScene
from .recal_scene import ATTRIBUTE, RecalRules, modified

STAGE = "crisis_v2_05-01"
LEVEL = "Obt/Crisis/V2/level_" + STAGE
SUPPLY = "enemy_3012_tjgcb"
SOLDIER = "enemy_10164_tjgxb"
BRUSH = "enemy_10167_tjgsfj_2"
FISH = "enemy_10168_tjgly"
DOG = "enemy_1123_spsbr_2"
THIEF = "enemy_10169_tjgtsz_2"
FROG = "enemy_10058_cjfrog"
MOUNTAIN = "enemy_10166_tjgdlb"
KNIFE = "trap_286_tjgsd"
WORDS = {"Camp":"trap_291_zibin", "Highland":"trap_292_zishan", "Fortune":"trap_289_zicai"}
RIDGE = "trap_285_tjggt"
MASKS = {"char_cost_guard_1": ("WARRIOR", "SUPPORT"), "char_cost_mage_1": ("CASTER", "SPECIAL")}
IMMUNE = {"stunimmue": "stunImmune", "frozenimmue": "frozenImmune", "AttractedImmune": "attractImmune"}
NAMES = {**ATTRIBUTE, "EP_DAMAGE_RESISTANCE":"epDamageResistance", "EP_RESISTANCE":"epResistance"}


@cache
def tree():
    data = json.loads((MODEL_DIR / "dimo-contracts-V079.json").read_text("utf8"))
    if data["stage"] != STAGE:
        raise ValueError("涤墨指标表与主图不匹配")
    return data


def selection(request):
    return select_tree(request, tree(), "涤墨")


def contract_selection(request):
    chosen, _ = selection(request)
    rows = []
    for n in chosen:
        description = n["description"]
        if "{-value}" in description:
            description = description.replace("{-value}", str(-n["effects"][0]["board"]["value"]))
        rows.append(dict(id=n["rune"], node=n["id"], pack=n["pack"], name=n["name"],
                         score=n["score"], dimension=n["dimension"], description=description))
    return rows


@dataclass
class DimoRules(RecalRules):
    scoring: dict = field(default_factory=dict)
    received: dict = field(default_factory=dict)
    env: dict = field(default_factory=dict)
    cost_classes: dict = field(default_factory=dict)
    device_costs: dict = field(default_factory=dict)
    extra_cost: int = 0
    char_stun: float = 0
    char_sp: float = 0
    force_withdraw: bool = False

    def prepare_panel(self, operator_id, profession, panel):
        result = super().prepare_panel(operator_id, profession, panel)
        if "cost" in result:
            result["cost"] = (result["cost"] + self.device_costs.get(operator_id, 0)) * self.cost_classes.get(profession, 1)
        return result


def _enemy(k, b, unit, buffs, mods):
    attrs = unit["attributes"]
    if k in ("enemy_attribute_add","enemy_attribute_additive_mul"):
        for name, value in b.items():
            if name != "enemy":
                mods[NAMES[name]].append((k.removeprefix("enemy_attribute_"), value))
    elif k == "enemy_weight_add":
        mods["massLevel"].append(("add",b["value"]))
    elif k == "enemy_life_reduce_add":
        unit["lifePointReduce"]["m_value"] += int(b["life_point"])
    elif k == "enemy_dynamic_ability_new":
        attrs[IMMUNE[b["key"]]] = dict(m_defined=True, m_value=True)
    elif k == "enemy_abnormal_immune" and b["sleeping"]:
        attrs["sleepImmune"] = dict(m_defined=True, m_value=True)
    elif k == "enemy_talent_blackb_add":
        for name,value in b.items():
            if name != "enemy":
                row, = (v for v in unit["talentBlackboard"] if v["key"] == name)
                row["value"] += value
    elif k in ("enemy_reuse_existent_selector","enemy_change_select_target_source","enemy_mode_range_extendable"):
        buffs[k] = b
    elif k == "env_gbuff_new_with_verify":
        buffs[b["key"]] = b
        if b["key"] == "enemy_add_block_volume":
            base = attrs["blockVolume"]
            base.update(m_defined=True, m_value=max(1,base["m_value"]) + b["block_volume"])
        elif b["key"] == "enemy_status_resistance":
            attrs["statusResistance"] = dict(m_defined=True, m_value=True)
    else:
        raise ValueError(f"未识别的涤墨敌人指标 {k}")


def _rules(level, enemies, request, tables):
    chosen, score = selection(request)
    rules = DimoRules(score["score"], tuple(n["rune"] for n in chosen), scoring=score)
    rules.enemy_buffs = {uid:{} for uid in enemies}
    mods = {uid:defaultdict(list) for uid in enemies}
    opts = level["options"]
    for base in level["runes"]:
        b = bb(base["blackboard"])
        if base["key"] == "env_system_new" and b["key"] == "env_037_act49side_print_manager":
            rules.env = b
        elif base["key"] == "char_cost_add":
            rules.device_costs[b["char"]] = int(b["value"])
        else:
            raise ValueError(f"涤墨原图规则变化 {base['key']}")
    for n in chosen:
        rune = n["rune"]
        for item in n["effects"]:
            k, b = item["key"], item["board"]
            if k.startswith("enemy_") or "enemy" in b:
                for uid in [b["enemy"]] if "enemy" in b else enemies:
                    _enemy(k, b, enemies[uid], rules.enemy_buffs[uid], mods[uid])
            elif k == "env_gbuff_new_with_verify":
                key = b["key"]
                if key.startswith("enemy_damage_scale["):
                    damage = {"enemy_damage_scale[phy][additive]":"physical","enemy_damage_scale[mag][additive]":"arts"}[key]
                    rules.received[damage] = rules.received.get(damage,1.) + b["damage_scale"]
                elif key == "crisisv2_05_stun_on_hit_by_print":
                    rules.char_stun = b["duration"]
                elif key == "crisisv2_05_sp_recovery_down":
                    rules.char_sp = b["SP_RECOVER_RATIO"]
                elif key == "crisisv2_05_withdraw_surrounded_character":
                    rules.force_withdraw = b["char"] == KNIFE
                elif key not in ("common_apply_deploy_cost_post_delta","character_deploy_bleed","character_deploy_stun"):
                    raise ValueError(f"未识别的涤墨环境规则 {key}")
                # 后两种仅作用于先锋和重装，纯术编队没有对应目标。
            elif k == "assign_other_rune_blackb" and b["rune_alias"] == rules.env["rune_alias"]:
                rules.env.update(b)
            elif k == "map_tile_blackb_assign":
                def change(tile):
                    field, = (v for v in tile["blackboard"] if v["key"] == "zi_tile_type")
                    field["valueStr"] = b["zi_tile_type"]
                edit_tiles(level,b["location"],change)
            elif k == "level_hidden_group_enable":
                rules.enabled_groups.add(b["key"])
            elif k == "global_forbid_location":
                level["tilesDisallowToLocate"] = [*(level.get("tilesDisallowToLocate") or ()),
                                                  *(dict(row=r,col=c) for r,c in coordinates(b["location"]))]
            elif k == "global_lifepoint":
                opts["maxLifePoint"] = int(b["value"])
            elif k == "global_squad_num_limit":
                rules.squad_limit = int(b["value"])
            elif k == "global_placable_char_num_add":
                opts["characterLimit"] += int(b["value"])
            elif k == "global_cost_recovery_mul":
                opts["costIncreaseTime"] *= b["scale"]
            elif k == "global_deploy_cost_post_delta" and b["min_cost"] == 0:
                rules.extra_cost = -int(b["value"])
            elif k in ("char_respawntime_mul", "char_attribute_additive_mul"):
                rules.char_modifiers.append((k,"ALL",b))
            elif k == "char_cost_mul":
                rules.cost_classes.update(dict.fromkeys(MASKS[rune],b["scale"]))
            elif k == "char_cost_add":
                rules.device_costs[b["char"]] = rules.device_costs.get(b["char"],0) + int(b["value"])
            else:
                raise ValueError(f"未识别的涤墨指标 {rune} / {k}")
    for uid, changes in mods.items():
        for name, modifiers in changes.items():
            row = enemies[uid]["attributes"][name]
            base = row["m_value"] if row["m_defined"] else 0
            row.update(m_defined=True, m_value=modified(base,modifiers))
    for wave in level["waves"]:
        for frag in wave["fragments"]:
            for action in frag["actions"]:
                if action["hiddenGroup"] in rules.enabled_groups:
                    action["hiddenGroup"] = None
    cards = tables.device_table("excel/character_table.json")
    for preset in level["predefines"]["tokenCards"]:
        uid = preset["inst"]["characterKey"]
        if uid not in (KNIFE, *WORDS.values()):
            continue
        attrs = cards[uid]["phases"][0]["attributesKeyFrames"][0]["data"]
        panel = rules.prepare_panel(uid,"TRAP",attrs)
        # 书刀允许取下山脊所在的山字。实际落点仍限字格。
        allowed = ("MELEE", "RANGED") if uid == KNIFE else ("MELEE",)
        rules.token_cards[uid] = dict(initial_count=preset["initialCnt"],panel=panel,slots=0,buildable=allowed)
    return rules


def load_scene(tables, request):
    tables.begin_scene()
    tables.select_stage(STAGE)
    level = deepcopy(tables.read("levels/"+LEVEL.lower()+".json"))
    db = {r["Key"]:r["Value"] for r in tables.read("levels/enemydata/enemy_database.json")["enemies"]}
    enemies = {}
    for ref in level["enemyDbRefs"]:
        uid = ref["id"]
        if not ref["useDb"] or ref["level"] != 0:
            raise ValueError(f"涤墨敌人等级改变 {uid}")
        row, = (r for r in db[uid] if r["level"] == 0)
        original = row["enemyData"]
        patch = ref["overwrittenData"] or {}
        unit = overlay(original,patch)
        board = {p["key"]:p for p in original.get("talentBlackboard") or ()}
        board.update((p["key"],p) for p in patch.get("talentBlackboard") or ())
        unit["talentBlackboard"] = list(board.values())
        enemies[uid] = deepcopy(unit)
    rules = _rules(level,enemies,request,tables)
    stage = dict(stageId=STAGE,levelId=LEVEL,code="大炎",name="墨染书阁",difficulty=None,stageType=None)
    return OpeningScene(stage,level,enemies,[],{},{},tables.source,recal=rules)
