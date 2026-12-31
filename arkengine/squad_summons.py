"""共享地面召唤物的部署记录、仇恨、承伤、阻挡和撤退。"""

from .attributes import base_integer_at_level
from .blocking import StationaryBlockSearch
from .damage import HP_EPSILON
from .necras_servants import permits_summon
from .volley_damage import _raw_f32


class GroundSummons:
    def __init__(self, owner):
        self.owner = owner
        self.b = owner.arena.b
        self.live = {}
        self.at = {}
        self.token_id, self.prefab = next(iter(owner.ev["tokens"].items()))
        data = owner.tables.read("excel/character_table.json")[self.token_id]
        self.phase = data["phases"][owner.card["elite"]]
        frames = self.phase["attributesKeyFrames"]
        self.base = frames[-1]["data"]
        buffs = (owner.card["module_phase"] or {}).get("tokenAttributeBlackboard") or {}
        bonus = {r["key"]: r["value"] for r in buffs.get(self.token_id, ())}

        def stat(key):
            return _raw_f32(
                base_integer_at_level(frames, owner.card["level"], key)
                + bonus.get("max_hp" if key == "maxHp" else key, 0)
            )

        self.hp, self.atk, self.defense = map(stat, ("maxHp", "atk", "def"))
        self.res = _raw_f32(self.base["magicResistance"] + bonus.get("magic_resistance", 0))
        self.radius = next(
            a["fields"]["m_Radius"]
            for a in self.prefab["components"]
            if a["script"] == "CircleCollider2D" and not a["path"]
        )
        self.offset = None
        scene = self.b.world.scene
        self.disallowed = {(p["row"], p["col"]) for p in scene.level["tilesDisallowToLocate"] or ()}
        self.candidates = [
            dict(
                s,
                row=0,
                col=0,
                instance_uid=self.b.world.births[k]["order"],
                motion_mode="FLY" if s.get("airborne") else "WALK",
                special_condition_passed=not s.get("block_free", False),
            )
            for k, s in self.b.world.stats.items()
        ]
        self.volumes = {
            k: scene.enemies[s["enemy_key"]]["attributes"]["blockVolume"]["m_value"]
            for k, s in self.b.world.stats.items()
        }
        owner.arena.ground_summons[owner.uid] = self

    def legal(self, frame, pos, options):
        b = self.b
        r, c = pos
        if not (0 <= r < b.scene["rows"] and 0 <= c < b.scene["cols"]) or pos in b.orders.field.occupied:
            return False
        tile = b.world.scene.tile(*pos)
        for event in b.request.get("tile_build_events", ()):
            if event["frame"] <= frame and pos == (event["row"], event["col"]):
                tile = {**tile, **event["changes"]}
        return permits_summon(tile, options, pos in self.disallowed)

    def spawn(self, frame, pos, expires, reason):
        b, o = self.b, self.owner
        if pos in b.orders.field.occupied:
            raise ValueError("召唤物不能覆盖已占用的格子")
        serial = o.arena.ground_serial.get(self.token_id, 0) + 1
        o.arena.ground_serial[self.token_id] = serial
        uid = f"{self.token_id}#{serial}"
        place = dict(row=pos[0], col=pos[1], frame=frame, direction=o.placement["direction"])
        token = dict(
            id=uid,
            summoner=o.uid,
            placement=place,
            position=pos,
            order=serial,
            radius=self.radius,
            maximum=self.hp,
            hp=self.hp,
            healable=False,
            defense=self.defense,
            expires=expires,
            pending=None,
        )
        self.live[uid] = b.units[uid] = token
        self.at[pos] = uid
        b.orders.field.occupied.add(pos)
        capacity = int(self.base["blockCnt"])
        block = b.blockers[uid] = StationaryBlockSearch(
            b.tables,
            dict(position=pos, holder=uid, capacity=capacity, mode="WALK", first_search_frame=frame + 1),
            self.candidates,
        )
        for k, volume in self.volumes.items():
            if volume >= 0:
                block.candidates[k]["base_volume"] = volume
        b.world.receiver.defenses[uid] = self.defense
        b.world.receiver.resistances[uid] = self.res
        if b.world.incoming:
            b.world.incoming.units[uid] = dict(
                placement=place.copy(),
                order=b.world.next_summon_order(),
                radius=self.radius,
                hp=self.hp,
                defense=self.defense,
                offset=self.offset,
            )
            b.world.incoming.move_holder(uid, *pos)
        if b.necras:
            b.necras.entity_order.append(uid)
        o.log(
            "servant_spawn",
            frame,
            servant=uid,
            position=pos,
            reason=reason,
            capacity=capacity,
            hp_q32=self.hp,
            defense_q32=self.defense,
            expiry=expires,
        )
        return token

    def health(self, token, value):
        token["hp"] = max(0, min(value, token["maximum"]))
        incoming = self.b.world.incoming
        if incoming and token["id"] in incoming.units:
            incoming.units[token["id"]]["hp"] = token["hp"]
        return token["hp"]

    def damage(self, uid, loss):
        t = self.live[uid]
        return loss, self.health(t, t["hp"] - loss)

    def remove(self, frame, uid, reason):
        b = self.b
        token = self.live.pop(uid)
        pos = token["position"]
        del self.at[pos]
        blocker = b.blockers.pop(uid)
        for key in tuple(blocker.manager.blocked):
            b.world.stats[key]["blocked"] = False
            b.melee_clocks.pop((uid, key), None)
            b.melee_interrupts.pop((uid, key), None)
            b.log("release_block", frame, target=key, holder=uid)
        b.units.pop(uid)
        b.orders.field.occupied.discard(pos)
        if b.world.incoming:
            b.world.incoming.blocked_sources.difference_update(blocker.manager.blocked)
            b.world.incoming.withdraw(uid)
        b.world.receiver.defenses.pop(uid)
        b.world.receiver.resistances.pop(uid)
        if b.necras:
            b.necras.recycle_at[frame + b.necras.recycle_delay].append(uid)
        self.sync_flags(frame)
        self.owner.log("servant_leave", frame, servant=uid, reason=reason, position=pos)

    def sync_flags(self, frame):
        if self.b.world.wave.flags:
            self.b.world.wave.flags.update_blocked(
                {k for entry in self.b.blockers.values() for k in entry.manager.blocked}, frame
            )

    def cleanup(self, frame):
        for uid, t in tuple(self.live.items()):
            if t["hp"] <= HP_EPSILON:
                self.remove(frame, uid, "defeated")
            elif frame >= t["expires"]:
                self.remove(frame, uid, "expired")

    def withdraw(self, frame, action):
        uid = None if action.get("if_present") else action.get("servant")
        if uid is None:
            uid = self.at.get((action["row"], action["col"]))
        if uid in self.live:
            self.remove(frame, uid, "manual")
        else:
            missed = "servant_withdraw_skipped" if action.get("if_present") else "servant_withdraw_missed"
            self.owner.log(
                missed,
                frame,
                servant=uid,
                row=action.get("row"),
                col=action.get("col"),
                reason="not_deployed",
            )

    def close(self, frame):
        for uid in tuple(self.live):
            self.remove(frame, uid, "host_left")
        self.owner.arena.ground_summons.pop(self.owner.uid, None)
