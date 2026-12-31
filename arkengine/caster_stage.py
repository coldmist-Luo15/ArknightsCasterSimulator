"""Select the implemented stage behaviour using the equipped squad and stage."""
from .aphris_channel import run_aphris_channel
from .aphris_magazine_stage import run_aphris_magazine_stage
from .aphris_relays import RELAY_INPUTS
from .ceobe_live import CeobeBattle
from .nightmare_live import NightmareBattle
from .necras_stage import NecrasBattle
from .hoolheyak_live import HoolheyakBattle
from .blaze_stage import run_blaze_stage
from .elemental_casters import BLAZE
from .caster_catalog import AMIYA, GALLUS, HAZE, IRIS, MORPHEUS_NAMES, PURGATORY, REMOVED_SKILL_SLOTS, resolve_caster_loadout, stage_loadout, shared_barrier_loadout
from .caster_squad_stage import OrdinaryCasterSquad
from .squad_runtime import HANDLERS
from .morphs_stage import MorpheusBattle
from .carnelian_live import CarnelianBattle
from .carnelian_stage import run_carnelian_stage
from .ceobe_stage import run_ceobe_stage
from .ebenholz_stage import run_ebenholz_stage
from .eyja_aura import EYJA
from .eyja_stage import run_eyja_stage
from .gallus_stage import run_gallus_stage
from .goldenglow_stage import run_goldenglow_stage
from .harmonie_water import run_harmonie_water_stage
from .harmonie_live import HarmonieBattle
from .hoolheyak_stage import run_hoolheyak_stage
from .hoolheyak_tornado import run_tornado_stage
from .ifrit_channel import run_ifrit_channel
from .ifrit_s2_stage import run_ifrit_stage
from .lappland_stage import run_lappland_stage
from .lin_stage import run_lin_stage
from .lin_s3_stage import run_lin_s3_stage
from .logos_stage import run_logos_s2_stage
from .logos_modes import run_logos_mode_stage
from .marcil_stage import run_marcil_stage
from .marcil_toggle import run_marcil_toggle
from .mantra_chain_stage import run_mantra_chain_stage
from .mantra_field import run_mantra_field
from .mostima_channel import run_mostima_channel
from .mostima_live import run_mostima_stage
from .nightmare_stage import run_nightmare_stage
from .nymph_stage import run_nymph_stage
from .opening_replay import run_opening
from .passenger_live import PassengerBattle
from .passenger_stage import run_passenger_stage
from .passenger_chain_stage import run_passenger_chain_stage
from .recal_scene import STAGE_ID as RECAL_H5_1, ORIGINAL_H5
from .qanik_link import run_qanik_stage
from .sbell_stage import run_sbell_stage
from .stage_channel import UnsupportedChannelScene
from .veen_stage import run_veen_stage


STAGE_SKILLS = {
    **{("sub_03-3-1","char_426_billro",s):(f"carnelian_s{s}",run_carnelian_stage) for s in (1,2,3)},
    **{("sub_03-3-1","char_1046_sbell2",s):(f"sbell_s{s}",run_sbell_stage) for s in (1,2,3)},
    ("sub_03-3-1","char_466_qanik",2): ("qanik_s2_lasso",run_qanik_stage),
    ("sub_03-3-1","char_4027_heyak",2): ("hoolheyak_s2",run_hoolheyak_stage),
    **{("sub_03-3-1","char_2013_cerber",s): ("ceobe_combat",run_ceobe_stage) for s in (1,2,3)},
    ("sub_03-3-1","char_180_amgoat",2): ("eyja_s2",run_eyja_stage),
    ("sub_03-3-1","char_213_mostma",2): ("mostima_s2_channel",run_mostima_channel),
    ("sub_03-3-1","char_4229_aphris",2): ("aphris_s2_channel",run_aphris_channel),
    ("sub_03-3-1","char_134_ifrit",3): ("ifrit_s3_channel",run_ifrit_channel),
    ("sub_03-3-1","char_4141_marcil",3): ("marcil_s3_blast",run_marcil_stage),
    ("main_01-09","char_472_pasngr",3): ("passenger_s3_storm",run_passenger_stage),
}

# These stage handlers own one active caster. Match the same card registry in the
# editor and planner, so adding a valid skill cannot leave a stale second allowlist.
SOLO_STAGE_HANDLERS = {
    "char_2013_cerber": (CeobeBattle, (1, 2, 3)),
    "char_4027_heyak": (HoolheyakBattle, (2, 3)),
    "char_164_nightm": (NightmareBattle, (1, 2)),
    NecrasBattle.uid: (NecrasBattle, (1, 2, 3)),
    PassengerBattle.uid: (PassengerBattle, (2, 3)),
    CarnelianBattle.uid: (CarnelianBattle, (1, 2, 3)),
    HarmonieBattle.uid: (HarmonieBattle, (1, 2)),
}

ORDINARY_STAGE_SKILLS = {
    ("char_4046_ebnhlz",3):run_ebenholz_stage,
    **{("char_1040_blaze2",s):run_blaze_stage for s in (1,2,3)},
    **{("char_164_nightm",s):run_nightmare_stage for s in (1,2)},
    **{("char_377_gdglow",s):run_goldenglow_stage for s in (1,2,3)},
    **{("char_1038_whitw2",s):run_lappland_stage for s in (1,2,3)},
    ("char_213_mostma",3):run_mostima_stage,
    **{("char_4146_nymph",s):run_nymph_stage for s in (1,2,3)},
    ("char_4141_marcil",1):run_marcil_toggle,
    ("char_4141_marcil",3):run_marcil_toggle,
    ("char_180_amgoat",3):run_eyja_stage,
    ("char_4133_logos",2):run_logos_s2_stage,
    **{("char_4133_logos",s):run_logos_mode_stage for s in (1,3)},
    ("char_4229_aphris",2):run_aphris_channel,
    ("char_4229_aphris",3):run_aphris_magazine_stage,
    ("char_297_hamoni",2):run_harmonie_water_stage,
    ("char_472_pasngr",2):run_passenger_chain_stage,
    ("char_472_pasngr",3):run_passenger_stage,
    ("char_134_ifrit",2):run_ifrit_stage,
    ("char_134_ifrit",3):run_ifrit_stage,
    **{("char_4226_veen",s):run_veen_stage for s in (1,2,3)},
    ("char_4204_mantra",2):run_mantra_chain_stage,
    ("char_4204_mantra",3):run_mantra_field,
    **{("char_4080_lin",s):run_lin_stage for s in (1,2)},
    ("char_4080_lin",3):run_lin_s3_stage,
    ("char_466_qanik",2):run_qanik_stage,
    **{("char_1046_sbell2",s):run_sbell_stage for s in (1,2,3)},
    **{("char_2013_cerber",s):run_ceobe_stage for s in (1,2,3)},
    **{("char_426_billro",s):run_carnelian_stage for s in (1,2,3)},
    ("char_4027_heyak",2):run_hoolheyak_stage,
    ("char_4027_heyak",3):run_tornado_stage,
    ("char_180_amgoat",2):run_eyja_stage,
    ("char_213_mostma",2):run_mostima_stage,
}


# A newly registered shared-only operator has no legacy fixed-frame stage.
# Sending such a fixed request to run_opening would leave the card idle.
SHARED_ONLY = frozenset(uid for uid, slot in HANDLERS if slot is not None).difference(
    SOLO_STAGE_HANDLERS, (uid for uid, _ in ORDINARY_STAGE_SKILLS)
)


def _run_with_recipients(handler, tables, request, squad, active_ids):
    recipients = [card["operator_id"] for card in squad if card["operator_id"] not in active_ids]
    for action in request["actions"]:
        if (action.get("kind") == "withdraw" and action.get("operator_id") in recipients and
                isinstance(action.get("when"),dict) and action["when"].get("delay",1) == 0):
            raise ValueError("普通图仅参与站位的队友在帧初撤退，请至少延迟 1 帧")
    from .battle_random import battle_observer
    observer = battle_observer.get()
    if observer is not None and hasattr(observer, "recipients"):
        observer.recipients.update(recipients)
    report = handler(tables, dict(request, squad=squad))
    if recipients:
        report["support_only_allies"] = recipients
    return report


def _ordinary_request(tables, request):
    from .opening_scene import ordinary_fragment_anchor
    clock = {"cost_input_order":"cost_before_input", "spawn_schedule":"native_wave", **request.get("clock", {})}
    if "fragment_start_frame" not in clock:
        anchor = ordinary_fragment_anchor(tables, request["stage_id"])
        if anchor is None:
            raise ValueError(f"关卡 {request['stage_id']} 缺少普通波次的首片段")
        clock["fragment_start_frame"] = anchor
    movement = {"first_born_tick_delay_frames":1, **request.get("movement", {})}
    return dict(request, clock=clock, movement=movement)


def run_caster_stage(tables, request):
    """A conditional input has to remain attributable even for direct API callers."""
    from .caster_start import trace_manual_inputs

    if not trace_manual_inputs.get() and any(
            a.get("when") or a.get("operator_id") in SHARED_ONLY for a in request.get("actions", ())):
        with trace_manual_inputs.set(True):
            return _run_caster_stage(tables, request)
    return _run_caster_stage(tables, request)


def _run_caster_stage(tables,request):
    stage_id = request.get("stage_id")
    morpheus = next((p for p in request.get("squad", ()) if
                     str(p.get("operator", p.get("operator_id"))).strip().casefold() in MORPHEUS_NAMES), None)
    if morpheus and tables.data_version != "V080":
        from .v080_tables import V080Tables
        tables = V080Tables()
    if stage_id == ORIGINAL_H5:
        from .recal_battle import OrdinaryH5Battle
        from .battle_snapshot import run_frame_battle
        return run_frame_battle(OrdinaryH5Battle, tables, request)
    if stage_id == RECAL_H5_1:
        from .recal_battle import run_recal_stage
        return run_recal_stage(tables, request)
    if stage_id == "crisis_v2_04-01":
        from .arclight_battle import ArclightBattle
        from .battle_snapshot import run_frame_battle
        return run_frame_battle(ArclightBattle,tables,request)
    if stage_id == "crisis_v2_05-01":
        from .dimo_battle import DimoBattle
        from .battle_snapshot import run_frame_battle
        return run_frame_battle(DimoBattle, tables, request)
    if isinstance(stage_id, str) and stage_id.lower().rsplit("/", 1)[-1].removeprefix("level_").startswith("crisis_v2_"):
        raise ValueError(f"危机合约主图 {stage_id} 可读原图，所选指标与满编同场战斗尚未接入正式整局入口")
    if isinstance(stage_id, str) and stage_id.startswith("level_recalrune_"):
        raise ValueError(f"全息关卡 {stage_id} 尚未接入整局执行。请按该图的赛季词条、地图机制和敌方行动补接正式入口")
    if "recal_rune_ids" in request:
        raise ValueError(f"关卡 {stage_id} 与全息词条不匹配，请核对所选模式的 stage_id")
    mode=request.get("scene_model")
    actions=request.get("actions",[])
    names = {IRIS:IRIS, "爱丽丝":IRIS, "iris":IRIS, HAZE:HAZE, "夜烟":HAZE, "haze":HAZE,
             PURGATORY:PURGATORY, "sp炎熔":PURGATORY, "sp 炎熔":PURGATORY, "炎狱炎熔":PURGATORY, "lava the purgatory":PURGATORY,
             AMIYA:AMIYA, "amiya":AMIYA, "阿米娅":AMIYA, "术师阿米娅":AMIYA, "术士阿米娅":AMIYA}
    casters = {names[key]: p for p in request["squad"]
                 if (key := str(p.get("operator", p.get("operator_id"))).strip().casefold()) in names}
    # A fixed single-caster report can include specialist-only fields, e.g. blessing_available.
    conditional = any(isinstance(a.get("when"), dict) for a in actions)
    # Legacy health probes name a receiver with a retired skill slot. Only that
    # explicitly hit, uncommanded ally is a recipient. Never downgrade a solver row.
    if mode is None and not conditional and request.get("incoming_hits"):
        holders = {h.get("holder") for h in request["incoming_hits"]}
        commanded = {a.get("operator_id") for a in actions if a.get("kind") == "skill"}
        casters = {uid: p for uid, p in casters.items()
                   if uid not in holders - commanded or p.get("skill") not in REMOVED_SKILL_SLOTS.get(uid, ())}
    fixed_solo = (len(request["squad"]) == 1 and actions and
                  all(a.get("operator_id") in ("char_1046_sbell2", "char_4204_mantra", "char_213_mostma", "char_134_ifrit",
                                                "char_4141_marcil", "char_2013_cerber", "char_4027_heyak", "char_164_nightm", PassengerBattle.uid, HarmonieBattle.uid, CarnelianBattle.uid, NecrasBattle.uid, "char_466_qanik", "char_4226_veen", BLAZE) for a in actions))
    if mode in (None, "caster_combat") and (
            conditional or any(a.get("operator_id") in SHARED_ONLY for a in actions) or
            mode == "caster_combat" and all("operator_id" in a for a in actions)
            and ("end_frame" not in request and not fixed_solo or request.get("ordinary_team")) or morpheus or casters):
        aliases = tables.read("excel/character_table.json")
        shared_names = {name.strip().casefold(): uid for uid, _ in HANDLERS
                        for name in (uid, aliases[uid]["name"], aliases[uid]["appellation"])}
        for pick in request["squad"]:
            uid = shared_names.get(str(pick.get("operator", pick.get("operator_id"))).strip().casefold())
            if uid:
                card = stage_loadout(tables, pick)
                if (uid, card["skill"]) in HANDLERS:
                    casters[uid] = pick
    # Retain Eyja's dedicated single-caster and Ifrit executors for legacy timelines.
    if casters or morpheus or (len(request["squad"]) == 1 and any("when" in a for a in actions)):
        for pick in request["squad"]:
            name = str(pick.get("operator", pick.get("operator_id"))).strip().casefold()
            if name in (EYJA, "艾雅法拉", "eyjafjalla"):
                casters[EYJA] = pick
    if NecrasBattle.uid in casters and not morpheus and any(
            a.get("kind") == "servant_withdraw" and "operator_id" not in a for a in actions):
        actions = [dict(a, operator_id=NecrasBattle.uid) if a.get("kind") == "servant_withdraw" and "operator_id" not in a
                   else a for a in actions]
        request = dict(request, actions=actions)
    if "char_4229_aphris" in casters and any(a.get("kind") in RELAY_INPUTS and "operator_id" not in a for a in actions):
        actions = [dict(a, operator_id="char_4229_aphris") if a.get("kind") in RELAY_INPUTS and "operator_id" not in a
                   else a for a in actions]
        request = dict(request, actions=actions)
    buttons = {a["operator_id"] for a in actions if a.get("kind") == "skill"}
    deployed = {a["operator_id"] for a in actions if a.get("kind", "deploy") == "deploy"}
    ordinary = None
    paired_deployment = bool(deployed & casters.keys()) and MorpheusBattle.uid not in deployed
    if morpheus and MorpheusBattle.uid in deployed and casters:
        from .morphs_squad import MorpheusSquad, LIVE_ALLIES
        team = {uid: p for uid, p in casters.items() if uid in LIVE_ALLIES}
        ordinary = MorpheusSquad if team else MorpheusBattle
        active = {MorpheusBattle.uid: morpheus, **team}
    elif casters and buttons <= casters.keys() and (buttons or paired_deployment or not deployed):
        ordinary, active = OrdinaryCasterSquad, casters
    elif morpheus and (len(request["squad"]) == 1 or MorpheusBattle.uid in deployed):
        ordinary, active = MorpheusBattle, {MorpheusBattle.uid: morpheus}
    if ordinary and mode in (None, "caster_combat"):
        if EYJA in active and "eyja_deployment_seed" in request:
            seed = request["eyja_deployment_seed"]
            if request.get("battle_random_seed", seed) != seed:
                raise ValueError("艾雅法拉部署与后续技能必须使用同一条战斗随机流")
            request = dict(request, battle_random_seed=seed)
        squad = [stage_loadout(tables, p) if p in active.values() else shared_barrier_loadout(
                 tables, p, position_only=True) for p in request["squad"]]
        return _run_with_recipients(ordinary.stage_run, tables.for_combat(request.get("battle_random_seed", 0)),
                                    _ordinary_request(tables, request), squad, set(active))
    tracked=any(k.startswith(("track_","sp_sample","cost_sample")) for k in request)
    operators={a.get("operator_id") for a in actions}
    blaze=len(request["squad"])==1 and str(request["squad"][0].get("operator",request["squad"][0].get("operator_id"))).casefold() in (
        BLAZE,"烛煌","blaze the igniting spark") and str(request["squad"][0].get("skill")).casefold() in (
        "2","3","s2","s3","沸血燎原","众恶的焚场","skchr_blaze2_2","skchr_blaze2_3")
    pair={"char_4046_ebnhlz","char_4080_lin"}
    shared=any(str(p.get("operator",p.get("operator_id"))).casefold() in ("林","lin","char_4080_lin")
               and str(p.get("skill")).casefold() in ("2","s2","荫庇","skchr_lin_2") for p in request["squad"])
    aphris="char_4229_aphris" in operators and any(str(p.get("operator",p.get("operator_id"))).casefold() in ("谬因","aphris","char_4229_aphris") and str(p.get("skill")).casefold() in ("2","3","s2","s3","临界瞬爆","混沌的本质","skchr_aphris_2","skchr_aphris_3") for p in request["squad"])
    snow=any(str(p.get("operator",p.get("operator_id"))).casefold() in ("圣聆初雪","pramanix the prerita","char_1046_sbell2") for p in request["squad"]) and len(request["squad"])==1
    logos=any(str(p.get("operator",p.get("operator_id"))).casefold() in ("逻各斯","logos","char_4133_logos") for p in request["squad"]) and len(request["squad"])==1
    eyja_in_squad=any(str(p.get("operator",p.get("operator_id"))).casefold() in ("艾雅法拉","eyjafjalla","char_180_amgoat") for p in request["squad"])
    eyja=eyja_in_squad and (len(request["squad"])==1 and "char_180_amgoat" in operators or
        PURGATORY in casters and buttons == {"char_180_amgoat"} or
        bool(request.get("ally_arts_hits")) and not operators.intersection(("char_4229_aphris","char_134_ifrit")))
    nymph=len(request["squad"])==1 and "char_4146_nymph" in operators and str(request["squad"][0].get("skill")).lower() in ("2","3","s2","s3","怵然震爆","心防溃决")
    marcil="char_4141_marcil" in operators and all(a.get("kind")!="skill" or a["operator_id"]=="char_4141_marcil" for a in actions)
    ifrit_support=operators=={"char_134_ifrit","char_180_amgoat"}
    continuous_solo=len(request["squad"])==1 and bool(operators.intersection(
        ("char_4204_mantra","char_134_ifrit","char_213_mostma","char_1038_whitw2","char_377_gdglow",GALLUS)))
    live_classes = SOLO_STAGE_HANDLERS
    actors=[p for p in request["squad"] if p.get("operator_id",p.get("operator")) in live_classes or
            str(p.get("operator","")).strip().casefold() in ("刻俄柏","ceobe","霍尔海雅","ho'olheyak","夜魔","nightmare","死芒","necrass","异客","passenger","卡涅利安","carnelian","和弦","harmonie")]
    live_handler=None
    skill_users={a["operator_id"] for a in actions if a.get("kind")=="skill"}
    if len(actors)>1 and len(skill_users)==1:
        actors=[p for p in actors if stage_loadout(tables,p)["operator_id"] in skill_users]
    if len(actors)==1:
        selected=stage_loadout(tables,actors[0])
        entry=live_classes.get(selected["operator_id"])
        if (entry and selected["skill"] in entry[1] and not (entry[0] is CarnelianBattle and (shared or marcil))
                and all(a.get("kind")!="skill" or a["operator_id"]==selected["operator_id"] for a in actions)):
            live_handler=entry[0].stage_run
    if PURGATORY in casters and (live_handler or eyja) and mode in (None, "caster_combat"):
        request = _ordinary_request(tables, request)
    # 旧开局请求的 first_affordable 由 opening_replay 的费用时钟解析，无观察窗口。
    if any("when" in a and a["when"] != "first_affordable" for a in actions):
        if not live_handler or mode not in (None, "caster_combat") or (request.get("track_damage") and "char_4046_ebnhlz" in operators):
            raise ValueError("该编队使用专项执行器，未提供条件输入时钟。请切换帧数轴或使用支持逐帧输入的编队")
        mode = "caster_combat"
        request = _ordinary_request(tables, request)
    if mode is None:
        if (not tracked and (live_handler or blaze or operators and (operators<=pair or continuous_solo or marcil or ifrit_support or shared or aphris or snow or logos or nymph or eyja)) and all("frame" in a for a in actions)
                and request.get("movement") and request.get("clock",{}).get("spawn_schedule")=="native_wave"):
            mode="caster_combat"
        else:
            return run_opening(request,tables=tables)
    if mode=="caster_combat" and request.get("track_damage") and "char_4046_ebnhlz" in operators:
        # Requests for the detailed range/HP diagnostic retain its recorded scenario format.
        return run_opening({k:v for k,v in request.items() if k!="scene_model"},tables=tables)
    if mode=="caster_combat":
        tables=tables.for_combat(request.get("battle_random_seed",request.get("eyja_deployment_seed",0)))
    load=shared_barrier_loadout if shared and len(request["squad"])>1 else stage_loadout
    if mode=="caster_combat" and live_handler:
        squad=[selected if p is actors[0] else shared_barrier_loadout(tables,p,position_only=True) for p in request["squad"]]
        return _run_with_recipients(live_handler, tables, request, squad, {selected["operator_id"]})
    if eyja and len(request["squad"])>1:
        squad=[stage_loadout(tables,p) if str(p.get("operator",p.get("operator_id"))).casefold() in ("艾雅法拉","eyjafjalla","char_180_amgoat")
               else shared_barrier_loadout(tables,p,position_only=True) for p in request["squad"]]
    elif marcil and len(request["squad"])>1:
        squad=[stage_loadout(tables,p) if str(p.get("operator",p.get("operator_id"))).casefold() in ("玛露西尔","marcille","char_4141_marcil","卡涅利安","carnelian","char_426_billro","莫斯提马","mostima","char_213_mostma")
               else shared_barrier_loadout(tables,p,position_only=True) for p in request["squad"]]
    elif aphris and len(request["squad"])>1:
        squad=[stage_loadout(tables,p) if str(p.get("operator",p.get("operator_id"))).casefold() in ("谬因","aphris","char_4229_aphris")
               else shared_barrier_loadout(tables,p,position_only=True) for p in request["squad"]]
    else:
        squad=[load(tables,pick) for pick in request["squad"]]
    if mode=="caster_combat":
        if blaze:
            return run_blaze_stage(tables,dict(request,squad=squad))
        if len(squad)==1 and squad[0]["operator_id"]==GALLUS:
            return run_gallus_stage(tables,dict(request,squad=squad))
        if marcil:
            return _run_with_recipients(run_marcil_toggle, tables, request, squad,
                                        {"char_4141_marcil", "char_426_billro", "char_213_mostma"})
        if len(squad)==1 and squad[0]["operator_id"]=="char_213_mostma":
            return run_mostima_stage(tables,dict(request,squad=squad))
        if len(squad)==1 and squad[0]["operator_id"] in ("char_4204_mantra","char_134_ifrit"):
            if squad[0]["operator_id"]=="char_134_ifrit":
                return run_ifrit_stage(tables,dict(request,squad=squad))
            handler=run_mantra_chain_stage if squad[0]["skill"]==2 else run_mantra_field
            return handler(tables,dict(request,squad=squad))
        if logos:
            handler=run_logos_s2_stage if squad[0]["skill"]==2 else run_logos_mode_stage
            return handler(tables,dict(request,squad=squad))
        if eyja:
            return _run_with_recipients(run_eyja_stage, tables, request, squad, {"char_180_amgoat"})
        if nymph:
            return run_nymph_stage(tables,dict(request,squad=squad))
        if snow:
            return run_sbell_stage(tables,dict(request,squad=squad))
        if aphris:
            return _run_with_recipients(run_aphris_channel, tables, request, squad, {"char_4229_aphris"})
        reason=None
        buttons=[a for a in request["actions"] if a.get("kind")=="skill"]
        if len(squad)==1:
            pick=squad[0]
            uid,slot=pick["operator_id"],pick["skill"]
            match=STAGE_SKILLS.get((request["stage_id"],uid,slot))
            handler=match[1] if match else ORDINARY_STAGE_SKILLS.get((uid,slot))
            if handler:
                card=resolve_caster_loadout(tables,uid,slot,pick["module"],skill_level=pick["skill_level"],
                                          module_level=pick["module_level"])
                manual=card["skill_row"]["skillType"]=="MANUAL"
                snow_suspend=uid=="char_1046_sbell2" and slot==2
                if buttons and not manual and not snow_suspend:
                    raise ValueError(f"{card['skill_row']['name']}由游戏自动触发，输入中含有手动技能操作")
                if manual and not buttons and handler not in (run_blaze_stage,run_nightmare_stage,run_goldenglow_stage,run_lappland_stage,run_ceobe_stage,
                                                               run_mantra_chain_stage,run_passenger_chain_stage,
                                                               run_marcil_toggle,run_lin_stage,run_lin_s3_stage,run_ebenholz_stage):
                    reason="本场未手动开技，此技能的关卡入口尚未单独结算全程普通攻击"
                else:
                    try:
                        return handler(tables,dict(request,squad=squad))
                    except UnsupportedChannelScene as unsupported:
                        reason=str(unsupported)
        deployed={a["operator_id"] for a in actions if a.get("kind","deploy")=="deploy"}
        if "char_4080_lin" in deployed and (len(squad)>=2 and all(a["operator_id"] in ("char_4080_lin","char_426_billro","char_4046_ebnhlz") for a in buttons)
                and any(p["operator_id"]=="char_4080_lin" and p["skill"]==2 for p in squad)
                or deployed=={"char_4080_lin","char_4046_ebnhlz"} and all(p["skill"]==3 for p in squad if p["operator_id"]=="char_4046_ebnhlz")):
            lin=next(p for p in squad if p["operator_id"]=="char_4080_lin")
            handler=run_lin_s3_stage if lin["skill"]==3 else run_lin_stage
            try:
                return handler(tables,dict(request,squad=squad))
            except UnsupportedChannelScene as unsupported:
                if any(a.get("kind")=="withdraw" for a in request["actions"]):
                    return dict(status="unresolved",combat_unresolved=str(unsupported),source=tables.source)
                reason=str(unsupported)
        if len(squad)==2 and {p["operator_id"] for p in squad}=={"char_134_ifrit","char_180_amgoat"}:
            ifrit=next(p for p in squad if p["operator_id"]=="char_134_ifrit")
            handler=run_ifrit_stage if ifrit["skill"] in (2,3) else None
            if handler:
                try:
                    return handler(tables,dict(request,squad=squad))
                except UnsupportedChannelScene as unsupported:
                    return dict(status="unresolved",combat_unresolved=str(unsupported),source=tables.source)
        if (len(squad)==2 and {p["operator_id"] for p in squad}=={"char_4141_marcil","char_426_billro"} and
                any(p["operator_id"]=="char_4141_marcil" and p["skill"]==1 for p in squad)):
            try:
                return run_marcil_toggle(tables,dict(request,squad=squad))
            except UnsupportedChannelScene as unsupported:
                return dict(status="unresolved",combat_unresolved=str(unsupported),source=tables.source)
        opening={k:v for k,v in request.items() if k!="scene_model"}
        if any(a.get("kind") in RELAY_INPUTS for a in request["actions"]):
            return dict(status="unresolved",combat_unresolved=reason or "此阵容中继器操作尚未接入",source=tables.source)
        if reason:
            opening.pop("battle_random_seed",None)
            opening.pop("map_random_seed",None)
            opening.pop("ally_skill_starts",None)
            opening.pop("enemy_invisible",None)
            opening.pop("marcil_allies",None)
            opening.pop("marcil_entry_mana",None)
        if "eyja_deployment_seed" in opening:
            opening.setdefault("track_skill_points",True)
        result=run_opening(opening,tables=tables)
        if reason:
            result["combat_unresolved"]=reason
        return result
    for alias,handler in STAGE_SKILLS.values():
        if mode==alias:
            return handler(tables,dict(request,squad=squad))
    raise ValueError(f"未接入的关卡计算入口 {mode}")
