"""Kalton placement, attacks, lethal damage and owned-token callbacks on the stage clock."""
from collections import defaultdict, deque

from .animated_attack_clock import single_spine_melee_timing
from .attack_range import circle_in_range, range_cells
from .attributes import base_integer_at_level
from .baked_mount import single
from .blocking import StationaryBlockSearch
from .damage import HP_EPSILON
from .fixed import ONE
from .necras_servants import summon_tiles, tile_of
from .volley_damage import _raw_f32


def kalton_tile_options(evidence):
    selector = next(c for c in evidence["character"]["components"]
                    if c["script"] == "NecromancerQueueTileSelector" and c["path"].startswith("Modes/Default/"))
    return selector["fields"]["_options"]


class Kaltons:
    def __init__(self, battle):
        self.load_model(battle)
        self.disallowed = {(p["row"], p["col"]) for p in battle.world.scene.level["tilesDisallowToLocate"] or ()}
        self.tile_state = {}
        self.tile_changes = defaultdict(list)
        for change in battle.request.get("tile_build_events", ()):
            self.tile_changes[change["frame"]].append(change)
        self.candidates = [dict(r, row=0, col=0, instance_uid=battle.world.births[k]["order"],
                           motion_mode="FLY" if r.get("airborne") else "WALK",
                           special_condition_passed=not r.get("block_free", False))
                           for k, r in battle.world.stats.items()]

    def load_model(self,battle):
        self.b = battle
        tables, card = battle.tables, battle.card
        self.token_id, = battle.ev["tokens"]
        prefab = battle.ev["tokens"][self.token_id]
        unit = tables.read("excel/character_table.json")[self.token_id]
        phase = unit["phases"][card["elite"]]
        frames = phase["attributesKeyFrames"]
        self.max_hp, self.atk, self.defense = (
            _raw_f32(base_integer_at_level(frames, card["level"], field)) for field in ("maxHp", "atk", "def"))
        self.base = frames[-1]["data"]
        ranges = tables.read("excel/range_table.json")
        self.area = ranges[phase["rangeId"]]
        self.crash_area = ranges[next(c["fields"]["_rangeId"] for c in prefab["components"] if c["script"] == "ConstBoxRange")]
        self.radius = next(c["fields"]["m_Radius"] for c in prefab["components"] if c["script"] == "CircleCollider2D" and not c["path"])
        timing, self.offset = single_spine_melee_timing(tables,self.token_id,prefab,self.base)
        self.release_delay, self.period = timing.hit_delay, timing.repeat_frames(battle.step)
        self.options = kalton_tile_options(battle.ev)
        self.live, self.at = {}, {}
        self.serial = 0
        self.queue, self.preferred = deque(), deque()
        node = tables.read("battle/buff_template_data.json")["morphs_s_3[spawn]"]["eventToActions"]["ON_BUFF_START"][0]
        self.delay = battle.ticks(next(r["value"] for r in node["_buff"]["blackboard"] if r["key"] == "interval"))

    def update_tiles(self, frame):
        for change in self.tile_changes.get(frame, ()):
            pos = change["row"], change["col"]
            self.tile_state.setdefault(pos, dict(self.b.world.scene.tile(*pos))).update(change["changes"])

    def enqueue(self, frame, reason, count=1, preferred=None, outside=False):
        if not self.queue:
            self.spawn_at = frame + self.delay
        self.queue.extend([reason] * count)
        if preferred is not None:
            self.preferred.append((preferred, outside))

    def next_tile(self):
        return self.preferred.popleft() if self.preferred else (None, False)

    def spawn_tile(self, frame, preferred, outside):
        b = self.b
        cells = b.owner_cells()
        candidates = summon_tiles(b, cells, self.options, self.disallowed, self.tile_state)
        # _DoFilter appends the verified queue entry to the ordinary range query before shuffling.
        if preferred in b.world.tiles and (outside or preferred in cells):
            candidates.extend(summon_tiles(b, [preferred], self.options, self.disallowed, self.tile_state))
        enemies = {k: pos for k, pos in b.world.positions[frame].items() if k in b.world.active[frame]
                   and b.alive(k) and not b.world.stats[k].get("airborne") and k not in b.dreams.asleep
                   and b.world.selectable(k, frame)}
        anchors = [pos for k, pos in enemies.items() if circle_in_range(*pos, b.radii[k], cells, box_query=True)]
        return self.choose_tile(candidates,preferred,enemies.values(),anchors)

    def choose_tile(self,candidates,preferred,positions,anchors):
        if not candidates:
            return None,None
        ordered = self.b.rng.select_targets(candidates,len(candidates))
        if preferred in ordered:
            return preferred,"queued_tile"
        occupied_by_enemy = {tile_of(pos) for pos in positions}
        for pos in ordered:
            if pos in occupied_by_enemy:
                return pos, "enemy_tile"
        if not anchors:
            return ordered[0], "random_tile"

        def distance_squared(tile, pos):
            dy, dx = single(tile[0] - single(pos[0])), single(tile[1] - single(pos[1]))
            return single(single(dx * dx) + single(dy * dy))

        return min(ordered, key=lambda tile: min(distance_squared(tile, pos) for pos in anchors)), "nearest_enemy"

    def attempt(self, frame, reason):
        b = self.b
        if len(self.live) < b.capacity():
            preferred, outside = self.next_tile()
            pos, rule = self.spawn_tile(frame, preferred, outside)
            if pos is not None:
                self.spawn(frame, pos, reason, preferred, rule)
                return
        # SpawnToken falls through to a second selector; UpgradeToken reads the same FIFO.
        preferred, _ = self.next_tile()
        if not self.live:
            b.log("kalton_summon_unavailable", frame, reason=reason, preferred=preferred)
            return
        # V080 _SortByStackThenTriggerTile shuffles before comparing stacks and tile priority.
        ordered = b.rng.select_targets(self.live.values(), len(self.live))
        def priority(token):
            if preferred is None:
                return token["stacked"], 2
            row, col = token["position"]
            return token["stacked"], min(2, abs(row-preferred[0]) + abs(col-preferred[1]))
        t = min(ordered, key=priority)
        gain = not t["stacked"]
        self.stack(frame, t, True)
        self.health(t, self.max_hp)
        b.log("kalton_stacked" if gain else "kalton_healed", frame, servant=t["id"], reason=reason,
              preferred=preferred, position=t["position"], hp_q32=t["hp"])

    def spawn(self, frame, pos, reason, preferred, rule):
        b = self.b
        self.serial += 1
        uid = f"{self.token_id}#{self.serial}"
        place = dict(row=pos[0], col=pos[1], direction=b.placement["direction"], frame=frame)
        t = dict(id=uid, summoner=b.uid, placement=place, position=pos, hp=self.max_hp, maximum=self.max_hp,
                 order=self.serial, healable=False, radius=self.radius, stacked=False, pending=None,
                 next_attack=frame + (ONE + b.step - 1) // b.step + 1)
        self.at[pos] = uid
        self.live[uid] = b.units[uid] = t
        if getattr(b, "necras", None):
            b.necras.entity_order.append(uid)
        b.orders.field.occupied.add(pos)
        blocker = b.blockers[uid] = StationaryBlockSearch(b.tables, dict(position=pos, holder=uid, capacity=self.base["blockCnt"],
                                                         mode="WALK", first_search_frame=frame+1), self.candidates)
        for key, candidate in blocker.candidates.items():
            volume = b.world.scene.enemies[b.world.stats[key]["enemy_key"]]["attributes"]["blockVolume"]["m_value"]
            if volume >= 0:
                candidate["base_volume"] = volume
        b.world.receiver.defenses[uid] = self.defense
        b.world.receiver.resistances[uid] = _raw_f32(self.base["magicResistance"])
        if b.world.incoming:
            b.world.incoming.units[uid] = dict(placement=place.copy(), order=b.world.next_summon_order(),
                radius=self.radius, hp=t["hp"], defense=self.defense, offset=self.offset)
            b.world.incoming.move_holder(uid, *pos)
        b.log("kalton_spawn", frame, servant=uid, position=pos, reason=reason, capacity=b.capacity(),
              preferred=preferred, tile_rule=rule)

    def stack(self, frame, t, stacked):
        t["stacked"] = stacked
        blocker = self.b.blockers[t["id"]]
        manager = blocker.manager
        manager.capacity = int(self.base["blockCnt"] + stacked * self.b.talent1["block_cnt"])
        while manager.used > manager.capacity:
            key = next(reversed(manager.blocked))
            self.release_block(frame, t["id"], key)

    def release_block(self, frame, uid, key):
        b = self.b
        blocker = b.blockers[uid]
        blocker.manager.release(key)
        blocker.stable.pop(key, None)
        blocker.tweens.pop(key, None)
        b.world.stats[key]["blocked"] = False
        b.melee_clocks.pop((uid, key), None)
        if b.world.incoming:
            b.world.incoming.blocked_sources.discard(key)
        b.log("release_block", frame, holder=uid, target=key)

    def remove(self, frame, t, reason, *, keep_tile=False):
        b, uid = self.b, t["id"]
        for key in tuple(b.blockers[uid].manager.blocked):
            self.release_block(frame, uid, key)
        del self.live[uid], self.at[t["position"]], b.units[uid], b.blockers[uid]
        if getattr(b, "necras", None):
            b.necras.recycle_at[frame+b.necras.recycle_delay].append(uid)
        if not keep_tile:
            b.orders.field.occupied.discard(t["position"])
        if b.world.incoming:
            b.world.incoming.withdraw(uid)
        b.world.receiver.defenses.pop(uid)
        b.world.receiver.resistances.pop(uid)
        b.log("kalton_leave", frame, servant=uid, position=t["position"], reason=reason, stacked=t["stacked"])

    def health(self, t, hp):
        t["hp"] = hp
        incoming = self.b.world.incoming
        if incoming and t["id"] in incoming.units:
            incoming.units[t["id"]]["hp"] = hp

    def damage(self, frame, uid, source, loss, *, forced=False):
        b, t = self.b, self.live[uid]
        guarded = t["stacked"] and not forced
        # 同一帧后续命中与普通受击器必须使用相同的存活阈值。
        if not forced and t["hp"] - loss > HP_EPSILON:
            self.health(t, t["hp"] - loss)
            return loss, t["hp"]
        layers = 1 + int(forced and t["stacked"])
        if guarded:
            trigger = "layer_lost"
            self.stack(frame, t, False)
            self.health(t, self.max_hp)
            b.log("kalton_guard", frame, servant=uid, source=source, hp_q32=t["hp"])
        else:
            trigger = "overlap" if forced else "defeated"
            self.remove(frame, t, trigger, keep_tile=forced)
        for _ in range(layers):
            if b.slot == 1:
                b.s1_stacks = min(b.s1_stacks+1, int(b.bb["max_stack_cnt"]))
            b.crash(frame, t)
        prob = b.talent1["spawn_prob_morphs" if source == b.uid else "spawn_prob"]
        extra_prob = b.bb["talent@skill_spawn_prob"] if b.mode == 3 else 0
        for layer in range(1, layers + 1):
            extra = b.mode == 3 and b.rng.dice(extra_prob)
            if extra:
                self.enqueue(frame, "s3_extra")
            rebirth = b.rng.dice(prob)
            preferred = t["position"] if rebirth and not guarded else None
            if rebirth:
                self.enqueue(frame, "rebirth", preferred=preferred)
            b.log("kalton_summon_roll", frame, servant=uid, source=source, trigger=trigger, layer=layer,
                  extra_probability=extra_prob, extra=extra, rebirth_probability=prob, rebirth=rebirth,
                  preferred=preferred)
        return (0, self.max_hp) if guarded else (loss, 0)

    def advance(self, frame):
        b = self.b
        if self.queue and frame >= self.spawn_at:
            self.attempt(frame, self.queue.popleft())
            self.spawn_at = frame + self.delay
        for uid, t in list(self.live.items()):
            if t.get("stun_until",0)>frame:
                t["pending"]=None
                continue
            if t["pending"] and frame == t["pending"][0]:
                _, targets = t["pending"]
                t["pending"] = None
                for key in targets:
                    if b.alive(key) and b.world.receiver_at(key, frame):
                        for _ in range(1 + t["stacked"]):
                            b.hit(frame, key, uid, self.atk, 1, "kalton_hit", can_sleep=True, mark=True)
            if frame < t["next_attack"]:
                continue
            cells = range_cells(self.area, t["placement"], b.scene["rows"], b.scene["cols"])
            blocker = b.blockers[uid].manager
            targets = b.targets(frame, cells, held=blocker.blocked, ground_only=True, allow_sleep=True)
            targets.sort(key=lambda key: key not in blocker.blocked)
            # MeleeAttack casts on the SelectorTrigger's single INPUT_TARGET.
            targets = targets[:1]
            if targets:
                t["pending"] = frame + self.release_delay, targets
                t["next_attack"] = frame + self.period
            else:
                t["next_attack"] = frame + 3
