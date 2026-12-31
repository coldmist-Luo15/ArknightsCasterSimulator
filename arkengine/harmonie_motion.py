"""After a blocker leaves, the enemy finishes a committed attack before walking."""

from .blocking import StationaryBlockSearch
from .harmonie_water import _combat_clip
from .sbell_live import blocked_enemy_attack


class BlockingMotion:
    def __init__(self, battle):
        self.b = battle
        self.held = {}
        self.combat_end = {}
        self.resume_move = {}
        request = battle.request
        if request.get("blocker"):
            candidates = [
                dict(
                    row,
                    row=0,
                    col=0,
                    motion_mode="FLY" if row.get("airborne") else "WALK",
                    instance_uid=battle.world.births[key]["order"],
                )
                for key, row in battle.world.stats.items()
            ]
            battle.blockers["blocker"] = StationaryBlockSearch(battle.tables, request["blocker"], candidates)

    def blocked_attack(self, frame, uid, key):
        ready, _ = self.b.melee_clocks.get((uid, key), (None, None))
        if frame == ready:
            enemy = self.b.world.stats[key]
            if enemy["enemy_key"] not in self.b.melee_profiles:
                self.b.melee_profiles[enemy["enemy_key"]] = blocked_enemy_attack(
                    self.b.tables, self.b.world.wave, self.b.world.incoming, key
                )
            period = self.b.melee_profiles[enemy["enemy_key"]][1]
            clip = _combat_clip(self.b.tables, enemy["prefab"])
            winddown = min(period, self.b.ticks(clip)) if clip is not None else period
            self.combat_end[key] = frame + winddown + 1
            if uid == "blocker":
                self.b.melee_clocks[uid, key] = (frame + period, None)
        return uid == "blocker"

    def before(self, frame):
        # A departing holder releases eligibility immediately. A committed melee
        # animation finishes before the receiver resumes following its route.
        for key, uid in self.held.items():
            if uid not in self.b.blockers or self.b.blockers[uid].withdraw == frame:
                self.resume_move[key] = max(frame, self.combat_end.get(key, frame)) + 1

    def after(self, frame):
        held = {key: uid for uid, b in self.b.blockers.items() for key in b.manager.blocked}
        for key in self.held.keys() - held.keys():
            if self.b.alive(key):
                first = self.resume_move[key] = max(frame, self.combat_end.pop(key, frame)) + 1
                self.b.log(
                    "released_enemy_resume_move",
                    frame,
                    target=key,
                    first_move_frame=first,
                    position=self.b.world.positions[frame].get(key),
                )
                if _combat_clip(self.b.tables, self.b.world.stats[key]["prefab"]) is None:
                    self.b.world.note_mount(key, frame, "ordinary_blocked_attack_interval_before_move")
        self.held = held
        if self.b.world.wave.flags:
            self.b.world.wave.flags.update_blocked(set(held), frame)
