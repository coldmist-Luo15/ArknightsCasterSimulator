"""Sleep and nightmare are separate buffs. Only a damage-threshold wake emits the burst."""
from collections import defaultdict
from functools import partial

from .caster_prefabs import _prefab
from .fixed import ONE, mul
from .necras_servants import tile_of
from .ordinary_receiver_buffs import passive_buffs
from .volley_damage import _raw_f32


def innate_dream_resistance(tables, enemy, prefab):
    sleep = bool(enemy["attributes"]["sleepImmune"]["m_value"])
    nightmare = block_free = False
    for passive in passive_buffs(tables, "enemies", prefab):
        attrs = passive.get("attributes") or {}
        immunes = attrs.get("abnormalComboImmunes") or ()
        sleep |= 0 in immunes or "SLEEPING" in immunes
        nightmare |= 3 in immunes or "NIGHTMARE" in immunes
        block_free |= 3 in (attrs.get("abnormalFlags") or ())
    return sleep, nightmare, block_free


def nightmare_burst_profile(templates):
    """Resolve the short-lived pending buff separately from the six-second control."""
    listener_key = "morphs_s_2[nightmare_listener]"
    incoming = templates["nightmare"]["eventToActions"]
    chain = [a["$type"].split("+")[-1].split(",")[0] for a in incoming["ON_TAKE_DAMAGE"]]
    cleanup, = incoming["ON_BUFF_BEFORE_FINISH"]
    if (chain[-2:] != ["TriggerNightmareWake", "FinishBuff"]
            or "+FinishAllBuffsWithCertainAbnormalCombo," not in cleanup["$type"]
            or cleanup["_abnormalCombo"] != "SLEEPING"):
        raise ValueError("噩梦唤醒与清理睡眠的顺序已改变")
    events = templates[listener_key]["eventToActions"]
    short, = (a["_buff"] for a in events["ON_NIGHTMARE_WAKE"] if "_buff" in a)
    finish, = templates[short["templateKey"]]["eventToActions"]["ON_BUFF_FINISH"]
    gate, aoe = events["ON_BUFF_FINISH"][:2]
    if (short["lifeTimeType"] != "LIMITED" or finish["_buffKey"] != listener_key
            or "+FinishBuffsById," not in finish["$type"]
            or (gate["_blackboardKey"], gate["_condType"], gate["_valueToCompare"]) != ("wake_pending", "GT", 0)
            or "+AOEDamage," not in aoe["$type"] or not aoe["_useRadius"]):
        raise ValueError("噩梦有限时状态或伤害监听不符")
    seconds, = (p["value"] for p in short["blackboard"] if p["key"] == short["durationKey"])
    if seconds <= 0:
        raise ValueError("噩梦伤害延迟应为正")
    return seconds, aoe["_radius"]


class Dreams:
    def __init__(self, battle):
        self.b = battle
        buff = battle.tables.read("buff_table.json")["nightmare"]
        params = {r["key"]: r["value"] for r in buff["blackboard"]}
        self.ratio = _raw_f32(params["nightmare_wake_hp_ratio"])
        self.duration = params[buff["durationKey"]]
        templates = battle.tables.read("battle/buff_template_data.json")
        delay, self.radius = nightmare_burst_profile(templates)
        self.burst_delay = battle.ticks(delay)
        aura = next(c for c in battle.ev["character"]["components"]
                    if c["path"] == "Modes/S2/Body/GeneralAbilities/Ability0" and c["script"] == "GlobalAuraAbility")
        self.interval = battle.ticks(aura["fields"]["_buffs"][0]["triggerInterval"])
        self.asleep = {}
        self.sleep_sources = {}
        self.active = {}
        self.bursts = defaultdict(list)
        self.poll = {}
        self.external = defaultdict(list)
        self.immune, self.nightmare_immune, self.block_free = set(), set(), set()
        self.props = {}
        forced_props = {s["target"] for s in battle.request.get("enemy_target_flags", ()) if s["flag"] == "PROP_LIKE"}
        for key, row in battle.world.stats.items():
            enemy = battle.world.scene.enemies[row["enemy_key"]]
            sleep, nightmare, block_free = innate_dream_resistance(battle.tables, enemy, row["prefab"])
            if sleep:
                self.immune.add(key)
            if nightmare:
                self.nightmare_immune.add(key)
            if block_free:
                self.block_free.add(key)
            prefab = _prefab(battle.tables, "enemies", row["prefab"])
            prop = next((c["fields"] for c in (prefab or {}).get("components", ()) if c["script"] == "PropLikeEnemy"), None)
            if prop is not None:
                self.props[key] = prop
            if prop is not None or key in forced_props:
                battle.states[key].ordinary_hp_loss = partial(self.prop_damage, key)
        for span in battle.request.get("enemy_target_flags", ()):
            if span["flag"] == "SLEEPING":
                key = span["target"]
                start = max(span["start_frame"], battle.world.births[key]["frame"])
                if start <= span["end_frame"]:
                    self.external[start].append((key, span["end_frame"] + 1))
        self.sleeping = battle.world.sleeping = set()

    def is_prop(self, key, frame):
        flags = self.b.world.wave.flags.at(key, frame)
        if "PROP_LIKE" in flags:
            return True
        prop = self.props.get(key)
        if prop is None or not prop["_onlyAffectSpecificModeIndex"]:
            return prop is not None
        mode = next((int(f.removeprefix("ENEMY_MODE_")) for f in flags if f.startswith("ENEMY_MODE_")), None)
        if mode is None:
            self.b.world.note_mount(key, frame, "default_enemy_mode_0_for_conditional_prop_receiver")
            mode = 0
        return mode == prop["_specificModeIndex"]

    def prop_damage(self, key, frame, kind, amount):
        if not amount or not self.is_prop(key, frame):
            return amount
        prop = self.props.get(key)
        if prop and prop["_acceptSpecificDamageType"] and prop["_acceptDamageType"] != {"physical": 1, "arts": 2}[kind]:
            return 0
        return ONE

    def sleep(self, frame, key, end, *, source, record=True):
        b = self.b
        flags = b.world.wave.flags.at(key, frame)
        if key in self.immune or "SLEEP_IMMUNE" in flags or key in self.active or not b.alive(key):
            return
        sources = self.sleep_sources.setdefault(key, {})
        sources[source] = max(sources.get(source, end), end)
        self.asleep[key] = max(sources.values())
        self.sleeping.add(key)
        if key in b.world.positions[frame]:
            b.control(key, frame)
        if b.world.incoming and key in b.world.incoming.enemies:
            receiver = b.world.incoming.enemies[key]
            receiver.update(shot=None, sleep_until=self.asleep[key]-1)
        if record:
            b.log("morphs_sleep", frame, target=key, until=self.asleep[key], source=source)

    def release_source(self, frame, key, source):
        sources = self.sleep_sources.get(key, {})
        sources.pop(source, None)
        if key in self.active:
            return
        end = max(sources.values(),default=0)
        if end <= frame:
            self.clear(frame,key,"expired")
            return
        self.asleep[key] = end
        inc = self.b.world.incoming
        if inc and key in inc.enemies:
            inc.enemies[key]["sleep_until"] = end-1

    def clear(self, frame, key, reason):
        self.sleep_sources.pop(key, None)
        self.asleep.pop(key, None)
        dream = self.active.pop(key, None)
        self.sleeping.discard(key)
        inc = self.b.world.incoming
        if inc and key in inc.enemies:
            inc.enemies[key].pop("sleep_until", None)
        if dream:
            # V080 ON_BUFF_BEFORE_FINISH ends every remaining SLEEPING-combo buff.
            if hasattr(self.b, "end_sleep_buffs"):
                self.b.end_sleep_buffs(frame, key, reason)
            self.b.log("nightmare_end", frame, target=key, reason=reason, accumulated_q32=dream["damage"])
        return dream

    def advance(self, frame):
        b = self.b
        # The underlying sleep buff can outlive its effective status. Nightmare grants sleep immunity.
        for key in tuple(self.asleep):
            end = self.active[key]["end"] if key in self.active else self.asleep[key]
            if not b.alive(key) or frame >= end:
                self.clear(frame, key, "expired" if b.alive(key) else "target_left")
        for key, end in self.external.get(frame, ()):
            self.sleep(frame, key, end, source="stage_event")
        self.scan(frame)

    def scan(self, frame):
        b = self.b
        if b.mode != 2:
            self.poll.clear()
            return
        # The global aura starts each target's repeating check when it attaches.
        for key in b.world.stats:
            if key not in b.world.active[frame] or not b.alive(key):
                continue
            if frame < self.poll.get(key, frame):
                continue
            self.poll[key] = frame + self.interval
            if key in self.active:
                if self.active[key]["generation"] == b.generation:
                    self.active[key]["power"] = b.power()
                continue
            if key not in self.asleep or key in self.nightmare_immune or "NIGHTMARE_IMMUNE" in b.world.wave.flags.at(key, frame):
                continue
            pos = b.world.positions[frame][key]
            end = frame + b.ticks(self.duration * b.resistance(key, frame))
            cap = mul(_raw_f32(b.world.stats[key]["hp"]), self.ratio)
            self.active[key] = dict(end=end, damage=0, cap=cap, power=b.power(), generation=b.generation)
            self.sleeping.discard(key)
            if b.world.incoming and key in b.world.incoming.enemies:
                b.world.incoming.enemies[key]["sleep_until"] = end-1
            b.kaltons.enqueue(frame, "nightmare", preferred=tile_of(pos), outside=True)
            b.log("nightmare_start", frame, target=key, until=end, threshold_q32=cap, preferred=tile_of(pos))

    def damage(self, frame, key, amount):
        b, dream = self.b, self.active.get(key)
        if not dream or amount <= 0:
            return
        dream["damage"] += ONE if self.is_prop(key, frame) else amount
        if dream["damage"] >= dream["cap"]:
            pos = b.world.positions[frame].get(key) or b.world.positions[frame-1][key]
            self.clear(frame, key, "damage_threshold")
            self.bursts[frame+self.burst_delay].append((key, pos, dream))

    def burst(self, frame):
        b = self.b
        for key, pos, dream in self.bursts.pop(frame, ()):
            targets = b.nearby(frame, pos, self.radius, contact=False)
            b.log("nightmare_burst", frame, target=key, targets=targets)
            for target in targets:
                b.hit(frame, target, b.uid, dream["power"], b.bb["attack@wake_atk_scale"], "nightmare_burst_hit",
                      can_sleep=b.mode == 2, generation=dream["generation"])
