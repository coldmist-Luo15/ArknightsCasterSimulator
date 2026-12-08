"""Select action keys, timings and mount chains from a battle skin."""
def read_skin_actions(tables, member, skin_name, action_keys, mounts=(), *, front_only=(), allow_unbound=False):
    key = "decoded_skin", member, skin_name
    if key not in tables._prefab_data:
        tables._prefab_data[key] = tables.skin_data(member, skin_name)
    data = tables._prefab_data[key]
    keys = [k for k in data["bindings"] if k in action_keys]
    if len(keys) != len(set(keys)) or not allow_unbound and sorted(keys) != sorted(action_keys):
        raise ValueError("外观动作映射缺失或重复")
    result = {k: v for k, v in data.items() if k not in ("bindings", "views", "switch_seconds")}
    views = result["views"] = {}
    for side, all_tracks in data["views"].items():
        view = views[side] = {k: v for k, v in all_tracks.items() if k not in ("mounts", "actions")}
        actions = view["actions"] = {k: all_tracks["actions"][k] for k in keys if side != "back" or k not in front_only}
        if not allow_unbound and any("status" in a for a in actions.values()):
            raise ValueError(f"外观 {skin_name} 缺失 {side} 的动作片段")
        if mounts:
            view["mount_parents"] = {n: all_tracks["mounts"][field] for n, field in mounts}
    return result
