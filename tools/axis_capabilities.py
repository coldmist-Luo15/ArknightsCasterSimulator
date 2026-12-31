"""按连续输入能力选人。名单只限制提案，实际计算与结论由关卡执行器决定。"""

from arkengine.caster_catalog import MORPHEUS
from arkengine.caster_squad_stage import ACTORS
from arkengine.caster_stage import SOLO_STAGE_HANDLERS
from arkengine.morphs_squad import LIVE_ALLIES
from arkengine.recal_scene import STAGE_ID as RECAL

__all__ = ("ADVICE", "MODERN", "RECAL", "SOLO", "TOGETHER", "available", "compatible")

# Only the ordinary live_handlers in caster_stage that accept an ActionTimeline.
# These sets are exercised against the real stage entry. Extra cards on these
# paths would receive buffs but would not take their own autonomous turns.
TOGETHER = LIVE_ALLIES
MODERN = frozenset({*LIVE_ALLIES, MORPHEUS})
SOLO = {uid: slots for uid, (_, slots) in SOLO_STAGE_HANDLERS.items() if uid not in TOGETHER}

ADVICE = {
    "char_2015_dusk": "核对首击落点、Y 模组前后左右候选、实际回技和 S3 刷新的阻挡窗口。",
    "char_1040_blaze2": "火圈看承载者，地火看入格，弹药看全场灼燃和重燃期间的开技限制。",
    "char_2013_cerber": "对高防单体开技，检查杂兵是否分走选靶。",
    "char_4027_heyak": "借风团控密集波，按命中帧核浮空与脆弱。",
    "char_164_nightm": "核对治疗和闪避，自动技看目标剩余可走距离。",
    "char_450_necras": "核对死者与技能标记、仆役生成、接敌和阻挡数量。",
    "char_472_pasngr": "核对主靶、后续跳跃和停顿，不能以射程代替整条链。",
    "char_426_billro": "不开技时不计普攻。核对技能窗口、承伤和蓄力。",
    "char_297_hamoni": "优先看地面水域，技能期间的普攻还需目标被阻挡。",
    "char_1046_sbell2": "核对开技窗口、退态、自救和下一发承伤。",
    "char_180_amgoat": "查初始技力、火山实际分配目标和下轮缺口。",
    "char_4133_logos": "核对减抗、法术伤害与离手弹道，按整局看后段。",
    "char_377_gdglow": "核对浮游单元改靶、爆炸和索敌是否中断。",
    "char_1038_whitw2": "核对使魔、主靶和下一批的切换。",
    "char_4141_marcil": "核对法力与吟唱，收尾另查撤退和再部署。",
    "char_213_mostma": "核对自然回技加成与控制覆盖，保留后手。",
    "char_4229_aphris": "按中继器转向、延长和技能回收检查路径，再核实际受击与法穿。",
    "char_4146_nymph": "区分元素值结算和实际法伤，核对恐惧生效位置。",
    "char_4204_mantra": "核对法术伤害与元素效果触发先后。",
    "char_501_durin": "低费补漏，核对实际转火和承伤。",
}


def available(stage, uid, skill):
    from .axis_native import SHARED

    if stage in SHARED:
        try:
            SHARED[stage].factory(uid, dict(skill=skill))
        except ValueError:
            return False
        return True
    if uid == MORPHEUS:
        return skill in (1, 2, 3)
    return (uid in ACTORS and skill in TOGETHER.get(uid, ())) or skill in SOLO.get(uid, ())


def compatible(active, uid, *, shared=False):
    if shared or not active:
        return True
    proposed = active | {uid}
    return proposed <= (MODERN if MORPHEUS in proposed else ACTORS.keys())
