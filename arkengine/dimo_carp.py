"""浪里玄条的字形态。借用本局地面寻路，不消耗普通移动帧。"""
from .arclight_fields import cell
from .dimo_hostiles import clip_time
from .dimo_scene import FISH
from .fear_navigation import GroundFearNavigation
from .mystic_timing import fixed_wait_frames


# Act49SidePrintingManager 原生同名常量。高代价字格可经过，但不能作为闪现落点。
CHARACTER_TILE_ADJUSTABLE_MOVECOST = 1000
MAX_WEIGHT = 10_000_000
DISTANCE_TINT = 1000
TILE_EMPTY_WEIGHT_OFFSET = 1
TILE_NONE_WEIGHT_OFFSET = 100


def _next_cell(fields, e):
    """V079 从当前格向下、右、上、左求权重，仅严格更小时替换。"""
    b = fields.b
    nav = GroundFearNavigation(b.scene, static_terrain=True)
    for pos, word in fields.words.items():
        if word not in ("Empty", "Carp", "Pure") and pos in nav.cost:
            nav.cost[pos] = CHARACTER_TILE_ADJUSTABLE_MOVECOST
    cursor = e.cursor
    dest = next(c["target"] for c in cursor.route["commands"][cursor.index:] if c["kind"] in ("MOVE", "END"))
    cost, _ = nav.get_map((dest["row"], dest["col"]), False)
    r, c = cell(e.row, e.col)
    best, destination = MAX_WEIGHT, None
    for pos in ((r-1,c), (r,c+1), (r+1,c), (r,c-1)):
        if pos not in cost:
            continue
        tile = b.scene.tile(*pos)
        if tile["heightType"] != "LOWLAND" or tile["tileKey"] in ("tile_fence", "tile_fence_bound"):
            continue
        if pos in fields.words and fields.words[pos] != "Empty":
            continue
        offset = TILE_EMPTY_WEIGHT_OFFSET if pos in fields.words else TILE_NONE_WEIGHT_OFFSET
        weight = DISTANCE_TINT * cost[pos] + offset
        if weight < best:
            best, destination = weight, pos
    return destination


def try_dive(fields, e, pos):
    if fields.words.get(pos) != "Empty" or e.dive:
        return
    b = fields.b
    fields.change(pos, "Pure", e.id)
    e.cursor.hidden = e.hp_locked = True
    e.cursor.velocity = (0., 0.)
    e.forced = None
    e.sbell_attracted_until = -1
    e.sbell_frozen_until = e.sbell_cold_until = e.stun_until = 0
    e.wolf_fear = None
    b.block_assignments.pop(e.id, None)
    e.dive = "begin", b.frame + clip_time(b, FISH, "Skill_Begin")
    b.log("carp_dive", target=e.id, cell=pos, complete_frame=e.dive[1])


def surface(fields, e, printed):
    b = fields.b
    pos = cell(e.row, e.col)
    if fields.carp.pop(pos, None):
        fields.change(pos, "Empty", e.id)
    cd = e.board["1.cd_print" if printed else "1.cd_normal"]
    e.dive_ready = b.frame + fixed_wait_frames(cd / b.dt)
    e.dive = ("print" if printed else "out"), b.frame + clip_time(b, FISH, "Skill_End")
    b.log("carp_surface", target=e.id, cell=pos, printed=printed, complete_frame=e.dive[1],
          dive_ready=e.dive_ready)


def move_carp(fields, e):
    b, cursor = fields.b, e.cursor
    e.previous = cursor.position
    mode, due = e.dive
    if b.frame < due:
        return
    pos = cell(e.row, e.col)
    if mode in ("out", "print"):
        e.dive = None
        cursor.hidden = e.hp_locked = False
        if mode == "print" and not e.attr("stunImmune"):
            duration = e.skills["surface"]["stun_duration"] * (.5 if e.attr("statusResistance") else 1)
            e.stun_until = b.frame + fixed_wait_frames(duration / b.dt)
        b.log("carp_exposed", target=e.id, cell=pos, stunned_until=e.stun_until)
        return
    interval = e.skills["dive"]["enemy_tjgly_diving.interval"]
    e.dive = "swim", b.frame + fixed_wait_frames(interval / b.dt)
    if mode == "begin":
        cursor.position = pos
        fields.change(pos, "Carp", e.id)
        fields.carp[pos] = e
        return
    dest = _next_cell(fields, e)
    if dest is None:
        b.log("carp_wait", target=e.id, cell=pos, next_frame=e.dive[1])
        return
    fields.change(pos, "Empty", e.id)
    fields.carp.pop(pos)
    cursor.position = dest
    b.log("carp_jump", target=e.id, origin=pos, cell=dest)
    cmd = cursor.route["commands"][cursor.index]
    if cmd["kind"] == "MOVE" and dest == (cmd["target"]["row"], cmd["target"]["col"]):
        cursor.index += 1
        cursor.ticks = 0
    if dest in fields.words:
        fields.change(dest, "Carp", e.id)
        fields.carp[dest] = e
    else:
        surface(fields, e, False)
