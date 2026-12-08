"""Compile archived projectile components to numeric movement models."""
from arkengine.caster_prefabs import _prefab


def _movement(prefab):
    matches = [c for c in prefab["components"] if c["enabled"] and c["active"] and not c["path"]
               and c["script"] and (c["script"].endswith("Movement") or c["script"]=="AttachToTarget")]
    return matches[0] if len(matches) == 1 else None


def compile_flight(tables, key):
    """Bind serialized components once, retaining the options needed by the flight solver."""
    variants = {label: entry for suffix, label in (("", "base"), ("_logic", "logic"))
                if (entry := _prefab(tables, "[uc]projectiles", key + suffix)) is not None}
    if not variants:
        raise ValueError(f"弹体缺少运动参数 {key}")
    movements = [_movement(p) for p in variants.values()]
    logic = variants.get("logic", next(iter(variants.values())))
    mover = _movement(logic)
    model = {"movement": mover["script"] if mover else None}
    life = next((c["fields"] for c in logic["components"] if c["script"] == "SimpleProjectile"), {})
    if "_lifeTime" in life:
        model["lifetime"] = life["_lifeTime"]
    if mover and "_speed" in mover["fields"]:
        model["speed"] = mover["fields"]["_speed"]
    if not movements or any(m is None for m in movements):
        return dict(model, reason="projectile_movement_binding")
    script = movements[0]["script"]
    fields = movements[0]["fields"]
    if script == "AttachToTarget":
        flags = ("_checkReached","_immediatelyReach","_keepUpdate","_followTarget","_onlyReachedInTime")
        if (any(m["script"] != script or any(m["fields"][k] != fields[k] for k in flags) for m in movements)
                or not fields["_checkReached"] or fields["_onlyReachedInTime"]):
            predicate = "attachment_reach_options"
        elif fields["_immediatelyReach"]:
            predicate = "immediate"
        elif fields["_keepUpdate"] or fields["_followTarget"]:
            predicate = "attachment_position_update"
        else:
            predicate = "cached_position"
        return dict(model, kind="attached", predicate=predicate)
    if script not in ("AdvancedMovement", "ParacurveMovement"):
        return dict(model, reason="movement_class")
    prototype = "projectile_amgoat" if script == "AdvancedMovement" else "projectile_amgoat_s3"
    reference = _movement(_prefab(tables, "[uc]projectiles", prototype))["fields"]
    fields = mover["fields"]
    # These fields control rendering or events after the spatial predicate.
    # Height is independent of XY only for the ordinary paracurve branch.
    outside_reach = {"_rotateToTarget","_exactMatchCameraForward","_fixOnProjectileReached","_forceReachedWhenTimeup"}
    if script == "AdvancedMovement":
        outside_reach.update(("_clearTraceTargetWhenReached","_updateDelayTimeOnlyOnce","_delayAfterReached"))
    else:
        outside_reach.add("_raiseHeight")
    def settings(data):
        return {k:v for k,v in data.items() if k.startswith("_") and k not in outside_reach and k != "_speed"}
    if any(m["script"] != script or m["fields"]["_speed"] != fields["_speed"]
           or settings(m["fields"]) != settings(reference) for m in movements):
        return dict(model, reason="unreviewed_movement_settings")
    return dict(model, kind="homing_3d" if script == "AdvancedMovement" else "paracurve_xy")
