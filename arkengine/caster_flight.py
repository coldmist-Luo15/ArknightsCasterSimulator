"""Flight from an admitted projectile's first active movement tick to spatial reach."""
from math import isfinite

from .baked_mount import single
from .trace_motion import ordinary_trace_step, paracurve_horizontal_step


def _attached_reach(model,event):
    result = dict(projectile=event["projectile"],movement="AttachToTarget",
                  first_move_frame=event["frame"],scope="first_eligible_reach_check_after_start_delay")
    if model["predicate"] == "immediate":
        return dict(**result,status="reached",reach_frame=event["frame"],predicate="immediate_reach_callback")
    if model["predicate"] != "cached_position":
        return dict(**result,status="unresolved",reason=model["predicate"])
    if "attached_position" not in event or "cached_target_at_init" not in event:
        return dict(**result,status="unresolved",reason="attachment_stored_position_and_cached_destination_required")
    points = [event[k] for k in ("attached_position","cached_target_at_init")]
    if not all(len(p)==3 and all(type(x) in (int,float) and isfinite(x) for x in p) for p in points):
        raise ValueError("附着弹体需要初始化后实际写回的坐标和缓存目的坐标")
    delta = [single(single(x)-single(y)) for x,y in zip(*points)]
    x,y,z = (single(d*d) for d in delta)
    hit = single(single(x+y)+z) <= single(single(.1)**2)
    return dict(**result,status="reached" if hit else "outside_reach_at_first_check",
                reach_frame=event["frame"] if hit else None,predicate="cached_3d_distance")


def projectile_reach(tables, evidence, event):
    key = event["projectile"]
    if key not in evidence["projectiles"]:
        raise ValueError("当前干员、技能或模组没有该弹体")
    model = tables.flight_model(key)
    return simulate_flight(model, event, tables.fixed_timestep())


def simulate_flight(model, event, timestep):
    """Advance a bound movement model over the supplied per-frame target mounts."""
    key = event["projectile"]
    script = model["movement"]
    if "reason" in model:
        result = dict(status="unresolved", reason=model["reason"], projectile=key)
        if script:
            result["movement"] = script
        return result
    if model["kind"] == "attached":
        return _attached_reach(model, event)
    if model["kind"] not in ("homing_3d", "paracurve_xy"):
        raise ValueError(f"未知的弹道模型 {model['kind']}")
    round_position = event["round_position"]
    frame = event["frame"]
    samples = event["target_mounts"]
    pos = event["origin"]
    def valid_point(v):
        return len(v)==3 and all(type(n) in (int,float) and isfinite(n) for n in v)
    if (type(round_position) is not bool or not samples or not valid_point(pos)
            or isinstance(samples,(list,tuple)) and not all(map(valid_point,samples))):
        raise ValueError("飞行需要起点、逐活动帧三维目标挂点和取整模式")
    dt, speed = timestep, model["speed"]
    reached = None
    tick = 0
    for tick, target in enumerate(samples, 1):
        if not valid_point(target):
            raise ValueError("飞行中的目标挂点需要三个有效坐标")
        if model["kind"] == "paracurve_xy":
            pos, at_mount = paracurve_horizontal_step(pos, target, speed, dt, round_position)
        else:
            step = ordinary_trace_step(pos, target, effective_dt=dt, round_position=round_position, speed=speed)
            pos, at_mount = step.position, step.reached
        if at_mount:
            reached = tick
            break
    if not tick:
        raise ValueError("飞行至少需要一次目标挂点")
    return dict(status="reached" if reached is not None else "in_flight_at_horizon",
                scope="active_movement_until_spatial_reach", projectile=key, movement=script, speed=speed,
                first_move_frame=frame, reach_frame=frame+reached-1 if reached is not None else None,
                conditions=["valid_target_and_source", "no_speed_modifier_timeout_stop_or_early_collision"])
