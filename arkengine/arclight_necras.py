"""同场的死芒 S1/S2。法术、召唤与升级沿用 V079 的执行器。"""
from collections import deque
from math import hypot

from .animated_attack_clock import attack_interval
from .arclight_morphs import ReceiverView
from .attack_range import circle_in_range
from .baked_mount import baked_position, transform_point
from .caster_equipment_traits import _trait_values
from .caster_model import _assets
from .elemental_casters import _board
from .fixed import ONE, mul
from .marcil_deploy import _birth
from .mostima_aura import set_period
from .necras_servants import Servants, permits_summon, tile_of
from .necras_stage import NecrasBattle
from .recal_battle import Operator
from .skill_recovery import _divide, deploy_skill
from .volley_damage import _raw_f32


class ServantReceiver:
    uses_deployment_slot = False

    def __init__(self, group, token, offset):
        self.group, self.token = group, token
        self.body = group.radius, offset
        # 与独立执行器的 StationaryBlockSearch 一致，落地下一帧才搜索阻挡。
        self.first_search_frame = token["placement"]["frame"] + 1

    def receive_packet(self, source, damage, damage_type):
        t = self.token
        t["hp"] = max(0, t["hp"] - damage)
        if not t["hp"]:
            self.group.remove(self.group.b.arena.frame, t["id"], "defeated")
        return t["hp"]


class SharedServants(Servants):
    def __init__(self, handler):
        self.load_model(handler)
        self.base = handler.arena.scene.recal.prepare_panel(self.token_id, "TOKEN", self.base)
        self.at = {}
        track = self.bake[handler.view]["bakedMPDatas"]["Idle_2"]["1"]
        self.offset = transform_point(baked_position(track, 0, handler.dt), self.parents[handler.view])

    def available_tiles(self, opts):
        arena = self.b.arena
        occupied = arena.occupied()
        for a in arena.operators.values():
            if hasattr(a.handler, "active_relay_cells"):
                occupied.update(a.handler.active_relay_cells())
        return [p for p in sorted(self.b.owner_cells()) if p not in occupied
                and permits_summon(arena.scene.tile(*p), opts, p in arena.forbidden)]

    def enemy_tiles(self, frame, selector):
        arena = self.b.arena
        return {tile_of((e.row, e.col)) for e in arena.live.values()
                if selector["_targetMotion"] & (2 if e.airborne else 1)
                and arena.targetable(self.b.actor, e)}

    def spawn(self, frame, pos):
        h, arena = self.b, self.b.arena
        arena.token_serial += 1
        key = f"{self.token_id}#{arena.token_serial}"
        place = dict(frame=frame, row=pos[0], col=pos[1], direction=h.actor.direction)
        t = dict(id=key, position=pos, placement=place, order=arena.token_serial, dragon=False,
                 level=0, channel=None, pending=None, next_attack=frame+(ONE+h.step-1)//h.step+1)
        self.live[key], self.at[pos] = t, key
        panel = dict(self.base)
        card = dict(operator_id=self.token_id, panel_attributes=panel)
        actor = Operator(self.token_id, card, place, 0, 0, key, handler=ServantReceiver(self, t, self.offset))
        arena.operators[key] = arena.ground_blockers[key] = actor
        self.attributes(t)
        self.health(t, t["maximum"])
        h.log("servant_spawn", frame, servant=key, position=pos, level=0, dragon=False,
              capacity=panel["blockCnt"], hp_q32=t["hp"])
        return t

    def attributes(self, t):
        arena = self.b.arena
        a = arena.operators[t["id"]]
        count, resistance = self.combat_stats(t, arena.attack_speed(a))
        t["maximum"] = mul(t["maximum"], _raw_f32(1+getattr(arena.scene.recal, "lowland_hp", 0)))
        panel = a.card["panel_attributes"]
        panel.update(maxHp=t["maximum"]/ONE, atk=t["atk"]/ONE, magicResistance=resistance/ONE, blockCnt=count)
        panel["def"] = t["defense"]/ONE
        arena.trim_blocks(a.key)

    def health(self, t, value):
        self.b.arena.operators[t["id"]].hp = t["hp"] = min(t["maximum"], value)

    def remove(self, frame, uid, reason):
        arena = self.b.arena
        t = self.live.pop(uid)
        del self.at[t["position"]], arena.ground_blockers[uid]
        arena.release_blocks(uid)
        arena.operators.pop(uid).alive = False
        self.b.log("servant_leave", frame, servant=uid, position=t["position"], reason=reason,
                   level=t["level"], dragon=False)

    def advance(self, frame):
        arena = self.b.arena
        for key, t in list(self.live.items()):
            if key not in self.live:
                continue
            a = arena.operators[key]
            if frame >= t["next_attack"]:
                cells = self.cells(t)
                held = {k for k, holder in arena.block_assignments.items() if holder == key}
                targets = [e for e in arena.live.values() if not e.airborne and
                           (e.id in held or self.b.in_cells(e.id, (e.row, e.col), cells))
                           and arena.targetable(a, e)]
                if targets:
                    self.attributes(t)
                    e = min(targets, key=lambda x: (arena.block_assignments.get(x.id) != key, x.priority()))
                    t["pending"] = frame+t["hit_delay"], e.id
                    t["next_attack"] = frame+t["repeat_frames"]
                else:
                    t["next_attack"] = frame+3
            if t["pending"] and frame == t["pending"][0]:
                _, target = t["pending"]
                t["pending"] = None
                self.b.hit(frame, target, key, t["atk"], 1, "servant_hit")


class ArclightNecras(NecrasBattle):
    def __init__(self, arena, actor):
        self.arena, self.actor, self.card = arena, actor, actor.card
        self.tables, self.dt, self.rng = arena.tables, arena.dt, arena.rng
        self.slot = self.card["skill"]
        if self.slot not in (1, 2):
            raise ValueError("同场死芒仅装载一、二技能")
        self.ev = _assets(self.tables, self.card)
        self.bb = {r["key"]: r["value"] for r in self.ev["skill_blackboard"]}
        self.module, self.low_hp = _trait_values(self.card), _board(self.card, 1, "2")
        self.world, self.notes = ReceiverView(self), set()
        self.placement = dict(actor.place, tile_z=actor.place["tile_z"]-arena.tiles[actor.row, actor.col]["locate_height_offset"])
        self.view = "Back" if actor.direction == "UP" else "Front"
        self.sign = -1 if actor.direction == "LEFT" else 1
        self.generation, self.resume = arena.frame, arena.frame+1
        self.scene = dict(rows=arena.rows, cols=arena.cols)
        self.cells = self.area("base_range")
        self.gauge, _ = deploy_skill(self.tables, self.card, arena.frame)
        self.sp, self.step = self.gauge.state, self.gauge.step
        self.servants = SharedServants(self)
        self.spawn_queue, self.tile_queue = deque(), deque()
        node = self.ev["templates"]["necras_t_1"]["eventToActions"]["ON_OWNER_KILLED"][1]
        self.spawn_delay = self.ticks(next(r["value"] for r in node["_succeedNodes"][1]["_buff"]["blackboard"]
                                           if r["key"] == "interval"))
        self.links, self.events = {}, []
        self.sleeping, self.controls = set(), ()
        if self.slot == 2:
            self.skill_cells = self.area("skill_range")
            self.prepare_lasso()
        self.pending, self.flights = [], []
        self.cast, self.buff_end = None, -1
        self.next_attack = arena.frame + _birth(self.tables, self.card, self.ev, self.view)["born_exit_update"] + 1
        self.attack = next(c["fields"] for c in self.ev["character"]["components"]
                           if c["script"] == "RangedAttack" and c["path"] == "Modes/Default/Body/Attack")

    def log(self, kind, frame, **data):
        self.arena.log(kind, operator_id=self.uid, **data)

    def alive(self, key):
        return key in self.arena.live

    def invincible(self, key, frame):
        return self.arena.live[key].cursor.hidden

    def in_cells(self, key, pos, cells):
        return circle_in_range(*pos, self.arena.enemies[key].radius, cells, box_query=True)

    def death_of(self, enemy):
        self.death_in_range(self.arena.frame, enemy.id, (enemy.row, enemy.col))

    def power(self, frame):
        return self.arena.attack(self.actor, self.module.get("atk", 0) if frame < self.buff_end else 0)

    def servant_blocks(self):
        return {k for k, holder in self.arena.block_assignments.items() if holder in self.servants.live}

    def lasso_targets(self, frame):
        return [e.id for e in self.arena.targets(self.actor, self.skill_cells)]

    def lasso_flags(self, key, frame):
        return ()

    def attach_sleep(self, frame, key, flags, expires):
        e = self.arena.live[key]
        if e.attr("sleepImmune"):
            return False
        self.sleeping.add(key)
        e.sleep_until = expires
        e.hp_locked = True
        holder = self.arena.block_assignments.pop(key, None)
        if holder:
            self.log("release_block", frame, holder=holder, target=key)
        self.log("sleep_start", frame, target=key, until=expires)
        return True

    def wake_sleep(self, frame, key):
        e = self.arena.enemies[key]
        e.sleep_until = 0
        e.hp_locked = bool(getattr(e, "dive", None))
        self.log("sleep_end", frame, target=key)

    def hit(self, frame, key, source, power, scale, kind):
        e = self.arena.live.get(key)
        if not e or e.cursor.hidden:
            return
        a = self.actor if source == self.uid else self.arena.operators[source]
        threshold = mul(_raw_f32(e.attr("maxHp")), _raw_f32(self.low_hp["hp_ratio"]))
        hp_scale = self.low_hp["damage_scale"] if e.hp < threshold else 1
        power = mul(power, _raw_f32(scale))
        if a is self.actor and key in self.servant_blocks():
            power = mul(power, _raw_f32(self.module.get("atk_scale", 1)))
        self.arena.arts(a, e, power, kind=kind, output_raw=_raw_f32(hp_scale))

    def blast(self, frame, t):
        r, c = t["position"]
        targets = sorted((e for e in self.arena.live.values()
                          if hypot(e.row-r, e.col-c) <= self.bb["range_radius"]
                          and self.arena.targetable(self.actor, e)), key=lambda e: e.priority())
        self.log("servant_explosion", frame, servant=t["id"], position=(r, c),
                 level=t["level"], targets=[e.id for e in targets])
        for e in targets:
            self.hit(frame, e.id, self.uid, self.power(frame), self.bb["atk_scale"], "servant_blast")

    def press(self):
        f = self.arena.frame
        previous = self.cast
        self.button(f, {})
        if previous is None and self.cast:
            self.arena.skill_started(self.actor, self.cast["cast_frame"])
            if self.slot == 1:
                self.log("skill_pressed", f, skill=1, spell_frame=self.cast["spell_frame"], end_frame=self.cast["end"])
            else:
                self.log("skill_pressed", f, skill=2, spell_frame=self.cast["release"], targets=self.cast["targets"])

    def objects(self):
        if not self.actor.alive:
            return
        f = self.arena.frame
        self.summon_due(f)
        self.servants.advance(f)
        if self.cast:
            self.advance_cast(f)
        if self.cast is not None:
            return
        # finish() 令普攻早于自然回技一帧恢复。
        if f >= self.resume:
            set_period(self.sp, _divide(ONE, _raw_f32(self.arena.sp_rate(self.actor))), stopped=False)
            self.sp.advance(self.step)
        if f < self.next_attack:
            return
        held = self.servant_blocks()
        targets = [e for e in self.arena.live.values()
                   if (e.id in held or self.in_cells(e.id, (e.row, e.col), self.cells))
                   and self.arena.targetable(self.actor, e)]
        if not targets:
            self.next_attack = f+3
            return
        e = min(targets, key=lambda x: x.priority())
        period = attack_interval(self.card["panel_attributes"]["baseAttackTime"], self.arena.attack_speed(self.actor))
        self.release_attack(f, dict(id=e.id, col=e.col), self.attack, period, "Modes/Default", cached_power=self.power(f))
        self.log("attack_start", f, target=e.id)

    def coroutines(self):
        f = self.arena.frame
        for shot in self.pending:
            if shot["release_frame"] == f:
                shot["cached_power"] = self.power(f)
        self.bolts(f)

    def close(self):
        for key in list(self.links):
            self.unlink(self.arena.frame, key)
        self.cast = self.generation = None
        self.pending.clear()
        self.spawn_queue.clear()
        self.tile_queue.clear()
        for key in list(self.servants.live):
            self.servants.remove(self.arena.frame, key, "host_left")
