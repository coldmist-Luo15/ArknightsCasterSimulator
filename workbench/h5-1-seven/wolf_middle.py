"""React to the second pack's target split before the central cannon fires."""
from observed_timeline import B, E, J, L, M, T, W, cast, out, price, put, ready
from protected_central_guard import CentralGuard
from replay_southern_policy import MID, WING


class WolfMiddle(CentralGuard):
    def __init__(self, mode):
        super().__init__("threat-guard-aim")
        self.mode = mode
        self.second_cast = False
        self.cover = False
        self.wolf_wait = None
        self.second_wolf_delay = 32 if mode == "hold-short" else 76
        self.book_timed = False
        self.third_wait = False
        self.south_lock_used = False

    def wait_for_cannon(self, battle, act, stats, wolf, gun):
        frame = battle.frame
        if (frame == 6642 and wolf and ready(wolf, frame) and gun
                and not gun.cursor.hidden and gun.row < 1.65 and gun.col < 4.55):
            battle.actions[6642] = [a for a in battle.actions[6642] if a["operator_id"] != W]
            self.wolf_wait = frame + self.second_wolf_delay
        if self.wolf_wait and frame >= self.wolf_wait and wolf and ready(wolf, frame):
            act(cast(frame, W))
            stats["second-wolf-hold"] = frame
            self.wolf_wait = None

    def cover_from_c6(self, battle, act, stats, gun):
        frame = battle.frame
        if (frame == 6426 and J in battle.operators and gun and not gun.cursor.hidden
                and gun.row < 1.65 and (2, 5) not in battle.occupied()):
            battle.actions[6426] = [a for a in battle.actions[6426] if a["operator_id"] != B]
            act(put(frame, B, "C6", "l"))
            self.book_timed = True
            stats["wolf-book"] = frame
        if self.book_timed and frame == 8472 and B in battle.operators:
            act(out(frame, B))

    def hold_third_pack(self, battle, act, stats, wolf, gun):
        frame = battle.frame
        if frame == 9031 and wolf and (gun is None or gun.hp <= 16000 * 2**32):
            if any(e.id in WING and not e.cursor.hidden and e.hp >= 10000 * 2**32 for e in battle.live.values()):
                battle.actions[9031] = [a for a in battle.actions[9031] if a["operator_id"] != W]
                self.third_wait = True
        if (self.third_wait and 9120 <= frame < 9360 and wolf and ready(wolf, frame)
                and any(not e.cursor.hidden for e in battle.live.values())):
            act(cast(frame, W))
            self.third_wait = False
            stats["third-wolf-hold"] = frame

    def cover_south(self, battle, act, stats, gun):
        frame = battle.frame
        if not 9090 <= frame <= 9830 or self.south_lock_used:
            return
        logos = battle.operators.get(L)
        if self.owns_late_logos and logos and ready(logos, frame):
            targets = battle.targets(logos, logos.handler.skill_cells)
            if targets and targets[0].id in WING:
                self.south_lock_used = True
                act(cast(frame, L))
                stats["wolf-cover-lock"] = frame
        if (self.owns_late_logos or frame > 9400 or gun is not None or logos
                or battle.ready_at[L] > frame or battle.dp < price(battle, L)
                or (2, 5) in battle.occupied()):
            return
        if sum(a.uid != J for a in battle.operators.values()) >= battle.scene.level["options"]["characterLimit"]:
            return
        if any(e.id in WING and not e.cursor.hidden and 4.2 <= e.col <= 6.55
               and e.hp >= 7000 * 2**32 for e in battle.live.values()):
            battle.actions[9576] = [a for a in battle.actions[9576] if a["operator_id"] not in (M, L)]
            act(put(frame, L, "C6", "r"))
            self.owns_late_logos = True
            stats["wolf-cover-logos"] = frame

    def __call__(self, battle, act, stats):
        frame = battle.frame
        wolf = battle.operators.get(W)
        gun = battle.live.get(MID)
        if self.mode.startswith("hold") or self.mode in ("tail", "south-logos"):
            self.wait_for_cannon(battle, act, stats, wolf, gun)
        if self.mode == "book":
            self.cover_from_c6(battle, act, stats, gun)
        if self.mode == "tail":
            self.hold_third_pack(battle, act, stats, wolf, gun)
        if self.mode == "south-logos":
            self.cover_south(battle, act, stats, gun)
        if self.mode == "advance" and 6300 <= frame < 6642 and not self.second_cast:
            if wolf and ready(wolf, frame) and gun and not gun.cursor.hidden and gun.col >= 3.4:
                battle.actions[6642] = [a for a in battle.actions[6642] if a["operator_id"] != W]
                act(cast(frame, W))
                self.second_cast = True
                stats["second-wolf-advance"] = frame

        if frame in (7045, 7330, 7900, 8240, 8400, 8800, 9250):
            attached = sum(w["target"] == MID and w["mode"] == "attached" for w in wolf.handler.units) if wolf else 0
            stats[f"wolf-gate-{frame}"] = [
                attached, round(gun.hp / 2**32) if gun else 0,
                M in battle.operators, T in battle.operators,
            ]

        if self.mode in ("cover", "cover-fire") and frame == 7330:
            attached, hp, _, _ = stats["wolf-gate-7330"]
            if (wolf and attached <= 1 and hp >= 70000 and E not in battle.operators
                    and battle.ready_at[E] <= frame and battle.dp >= price(battle, E)
                    and (2, 5) not in battle.occupied()):
                battle.actions[8473] = [a for a in battle.actions[8473] if a["operator_id"] != E]
                act(put(frame, E, "C6", "l"))
                self.cover = True
                stats["wolf-cover"] = frame

        if self.mode == "cover-fire" and self.cover and 8110 <= frame < 8550:
            eye = battle.operators.get(E)
            if eye and gun and gun.hp >= 36000 * 2**32 and ready(eye, frame):
                targets = battle.targets(eye, eye.handler.skill_cells)
                if gun in targets and any(enemy.id in WING for enemy in targets):
                    act(cast(frame, E))
                    stats["wolf-cover-fire"] = frame
                    self.cover = False
                    super().__call__(battle, act, stats)
                    return True

        return super().__call__(battle, act, stats)
