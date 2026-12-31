"""烛煌定帧输入与条件输入共用一条逐帧战斗路径。"""

from fractions import Fraction
from types import SimpleNamespace

from .animated_attack_clock import attack_interval_raw
from .eyja_ignition import ignition_circle_overlap
from .mystic_timing import fixed_wait_frames
from .volley_damage import _raw_f32


def run_blaze_stage(tables, request):
    from .caster_squad_stage import OrdinaryCasterSquad

    result = OrdinaryCasterSquad.stage_run(tables, request)
    result.setdefault("ammunition", None)
    result.setdefault("reborn_mode", None)
    return result


def blaze_profile(evidence, slot, bb, panel, step):
    """Resolve both ordinary and skill projectiles from the same versioned assets."""
    parts = {
        (r["path"], r["script"]): r["fields"]
        for r in evidence["character"]["components"]
        if r["enabled"] and r["active"]
    }
    ordinary = parts["Modes/Default/Body/Attack", "RangedAttack"]
    ordinary_parts = {
        r["script"]: r["fields"]
        for r in evidence["projectiles"][ordinary["_projectileKey"]]["logic"]["components"]
    }
    mover = ordinary_parts["AdvancedMovement"]
    templates = evidence["templates"]
    normal_lifetime = (_raw_f32(ordinary_parts["SimpleProjectile"]["_lifeTime"]) + step - 1) // step
    p = SimpleNamespace(ordinary=ordinary, mover=mover, normal_lifetime=normal_lifetime)
    if slot == 1:
        (ring,) = templates["blaze2_s_1"]["eventToActions"]["ON_BUFF_TRIGGER"]
        ring_radius = ring["_rangeRadius"]
        damage = templates["blaze2_s_1[aura]"]["eventToActions"]["ON_BUFF_START"][0]
        if not damage["_assignRealDamageToBB"] or not damage["_noSourceDamage"]:
            raise ValueError("烛煌火圈需要快照和生命差回读")
        p.ring_radius = ring_radius
    elif slot == 2:
        attack = parts["Modes/S2/Body/Attack", "RangedAttack"]
        field_key = attack["_projectileKey"]
        field_life = next(
            r["fields"]["_lifeTime"]
            for r in evidence["projectiles"][field_key]["logic"]["components"]
            if r["script"] == "SimpleProjectile"
        )
        field_lifetime = (_raw_f32(field_life) + step - 1) // step
        (mover_s2,) = (
            r["fields"]
            for r in evidence["projectiles"][field_key]["logic"]["components"]
            if r["script"] == "AdvancedMovement"
        )
        (listener,) = (
            r["fields"]
            for r in evidence["character"]["components"]
            if r["active"]
            and r["enabled"]
            and r["path"] == "Modes/S2/Body/Talents/3"
            and r["script"] == "BuffToEnemyTileListener"
            and r["fields"]["_buffsWhenCasted"]
        )
        (field_buff,) = listener["_buffsWhenCasted"]
        (field_interval,) = (b["value"] for b in field_buff["blackboard"] if b["key"] == "interval")
        p.field_lifetime, p.mover_s2, p.field_interval = field_lifetime, mover_s2, field_interval
    elif slot == 3:
        attack = parts["Modes/S3/Body/Attack", "RangedAttack"]
        shell_key = attack["_projectileKey"]
        shell_parts = {
            r["script"]: r["fields"] for r in evidence["projectiles"][shell_key]["logic"]["components"]
        }
        projectile_life = shell_parts["SimpleProjectile"]
        shell_radius = shell_parts["CircleCollider2D"]["m_Radius"]
        delay = (_raw_f32(projectile_life["_lifeTime"]) + step - 1) // step
        (loss_buff,) = (
            b
            for r in evidence["skill"]["components"]
            if r["script"] == "ActiveBuffAbility"
            for b in r["fields"]["_buffs"]
            if b["templateKey"] == "blaze2_s_3[lose_hp]"
        )
        (loss_interval,) = (b["value"] for b in loss_buff["blackboard"] if b["key"] == "interval")
        p.shell_key, p.shell_radius, p.delay = shell_key, shell_radius, delay
        p.loss_interval = loss_interval
    if slot in (2, 3):
        skill_period = attack_interval_raw(
            _raw_f32(panel["baseAttackTime"]) + _raw_f32(bb["base_attack_time"]),
            _raw_f32(panel["attackSpeed"]),
        )
        skill_wait = fixed_wait_frames(Fraction(skill_period, step))
        p.attack, p.skill_period, p.skill_wait = attack, skill_period, skill_wait
    return p


def ring_overlap(world, frame, radius, center, row, body_radius):
    """PRTS specifies a centre test. Flag differences with V079's 1.5 circle plus body."""
    hit = ignition_circle_overlap(center, row, 1.7, 0)
    if hit != ignition_circle_overlap(center, row, radius, body_radius):
        world.note_mount(row["id"], frame, "blaze_s1_prts_center_1.7_vs_prefab_circle_plus_body")
    return hit
