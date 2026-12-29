"""涤墨敌人。沿用共用普攻时钟、仇恨、控制打断和追踪弹。"""
from .arclight_fields import cell
from .caster_prefabs import _prefab
from .dimo_scene import BRUSH, DOG, FISH, FROG, THIEF
from .lin_incoming import _ranged_attack
from .mystic_cycle import baked_key_sample
from .mystic_timing import fixed_wait_frames
from .recal_enemy_attacks import EnemyAttacks, _control, _spine_duration


def clip_time(battle, uid, key, *, event=False):
    """动作总长取自对应敌人的骨架。静态挂点只有一帧，不能用来定收招帧。"""
    t = battle.tables
    cache = ("dimo_clip", uid, key, event)
    if cache not in t._prefab_data:
        asset = _prefab(t, "enemies", uid)
        animator, = (c["fields"] for c in asset["components"] if c["script"] == "SingleSpineAnimator")
        clip = next(c for c in animator["_animations"] if c["animKey"] == key)
        if event:
            baked = t.read("bakemuzzledata/enemy/" + uid + ".json")["bakedAnimDatas"]["Default"]
            cue = baked["bakedEvents"][clip["animName"]]
            seconds = cue["eventTime"][cue["events"].index("OnAttack")]
            ticks = baked_key_sample(seconds, clip["speed"], battle.dt)[0]
        else:
            art = {FROG: "1", DOG: "6"}.get(uid, "25")
            ticks = fixed_wait_frames(_spine_duration(t, asset, uid, clip, art=art) / battle.dt)
        t._prefab_data[cache] = ticks
    return t._prefab_data[cache]


class DimoHostiles(EnemyAttacks):
    passive = frozenset()

    def _body(self, actor):
        if hasattr(actor.handler, "body"):
            return actor.handler.body
        return super()._body(actor)

    def current_profile(self, e):
        mode = e.stolen if e.key == THIEF else e.key == FROG and not e.coins
        key = e.key, mode
        if key not in self.profiles:
            self.profiles[key] = self.profile(e)
        return self.profiles[key]

    def profile(self, e):
        b = self.b
        uid = e.prefab
        parts = _prefab(b.tables, "enemies", uid)["components"]
        ranged = uid in (THIEF, BRUSH) or uid == FROG and e.coins > 0
        mode = "Melee" if uid == FROG and not ranged else "1" if e.stolen else "Default"
        path = ("" if uid == DOG else "Modes/") + mode + "/Body/" + ("Attack" if ranged else "Combat")
        attack, = (c["fields"] for c in parts if c["path"] == path and c["script"] in ("MeleeAttack", "RangedAttack"))
        key = attack["_animKey"]
        interval = e.attr("baseAttackTime") * 100 / e.attr("attackSpeed")
        row = dict(kind="melee", radius=0, limit=1, interval=interval, damage_type=attack["_damageType"],
                   select_at_spell=attack["_selectTargetTiming"] == 1,
                   attack_scale=attack["_atkScale"], wait=clip_time(b, uid, key, event=True))
        if ranged:
            row.update(_ranged_attack(b.tables, e.unit, uid, attack_path=path), kind="spell")
            row["height"], = (c["fields"]["_height"] for c in parts if c["script"] == "Enemy")
            if uid == FROG:
                row["attack_scale"] = e.board["Attack.attack@atk_scale"]
                row["limit"] = int(e.board.get("Attack.attack@max_target", 1))
            if uid == THIEF and e.stolen:
                change = e.buffs.get("crisisv2_05_tjgtsz_check_erase_mode", {})
                row["radius"] += change.get("ABILITY_RANGE_FORWARD_EXTEND", 0)
        row["duration"] = clip_time(b, uid, key)
        return row

    def _emit(self, e, p, actors):
        before = len(self.flights)
        super()._emit(e, p, actors)
        if e.key == FROG and len(self.flights) > before:
            # A salvo can hit two units. Only a successful release consumes one coin.
            e.coins -= 1
            self.b.log("coin_released", source=e.id, remaining=e.coins,
                       targets=[shot[2].key for shot in self.flights[before:]])

    def holding(self, enemy):
        return (enemy.casting is not None or self.b.frame < enemy.sleep_until
                or super().holding(enemy))

    def _controlled(self, e):
        f = self.b.frame
        fear = getattr(e, "wolf_fear", None)
        return (f < e.stun_until or f < e.sleep_until or bool(fear and fear.buffs)
                or _control(e, f)[0])

    def _check_word(self, e):
        b = self.b
        f = b.frame
        pos = cell(e.row, e.col)
        words = b.fields.words
        if e.casting:
            skill, release, end = e.casting
            if self._controlled(e) and f < end:
                b.log("word_skill_interrupted", source=e.id, skill=skill, cell=pos)
                if skill == "erase" and e.written:
                    self._switch(e)
                e.casting = None
            elif f == release:
                word = words.get(pos)
                if skill == "write" and word == "Empty":
                    b.fields.change(pos, "Camp", e.id)
                    e.written = True
                elif skill == "erase" and word not in (None, "Empty", "Pure", "Carp"):
                    b.fields.change(pos, "Empty", e.id)
                    e.written = True
            elif f >= end:
                if skill == "erase" and e.written:
                    self._switch(e)
                e.casting = None
            return
        if f < e.scan or e.written:
            return
        # 检测器不会在跨过数个扫描点的施法结束后逐帧补扫。
        e.scan += (1 + (f - e.scan) // 30) * 30
        if e.cursor.hidden or self._controlled(e) or self.holding(e):
            return
        word = words.get(pos)
        if e.key == BRUSH and word == "Empty":
            skill = "write"
            delay, duration = clip_time(b, BRUSH, "Skill", event=True), clip_time(b, BRUSH, "Skill")
        elif e.key == THIEF and word not in (None, "Empty", "Pure", "Carp"):
            skill = "erase"
            board = e.skills[skill]
            delay, duration = (fixed_wait_frames(board[k] / b.dt) for k in ("interval", "duration"))
        else:
            return
        e.casting = skill, f + delay, f + duration
        b.log("word_skill_start", source=e.id, skill=skill, cell=pos, release_frame=f+delay, end_frame=f+duration)

    def _switch(self, e):
        e.stolen = True
        p = self.current_profile(e)
        self.b.log("thief_after_steal", source=e.id, atk=e.attr("atk"), radius=p["radius"],
                   speed=e.attr("moveSpeed") * (1 + e.skills["erase"]["move_speed"]))

    def objects(self):
        for e in self.b.live.values():
            if e.key in (THIEF, BRUSH):
                self._check_word(e)
        super().objects()
