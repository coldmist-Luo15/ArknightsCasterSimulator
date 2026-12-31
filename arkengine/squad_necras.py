"""死芒与同场术师共用敌人、阵亡事件、阻挡和地面格。"""

from .necras_stage import NecrasBattle
from .squad_ranged import RangedMember


class SquadNecras(RangedMember, NecrasBattle):
    def __init__(self, arena, actor):
        # Registry ordering and deaths before deployment matter for S3.
        self.bind(arena, actor)
        self.closed = True
        self.world.present = False
        self.sleeps = {}
        arena.b.necras = self

    def close(self):
        super().close()
        self.cleanup(self.frame)

    def power(self, frame):
        bonus = self.module.get("atk", 0) if frame < self.buff_end else 0
        return self.arena.attack(self.actor, bonus)

    def hit(self, frame, key, source, power, scale, kind):
        if key in self.sleeping and kind != "tether_hit" and not (self.slot == 2 and self.cast):
            return
        damage = super().hit(frame, key, source, power, scale, kind)
        if damage:
            self.after_hit(frame, key, damage)

    def lasso_flags(self, key, frame):
        flags = super().lasso_flags(key, frame)
        if self.arena.lift and self.arena.lift.lifted(key, frame):
            return (*flags, "LEVITATE")
        return flags

    def attach_sleep(self, frame, key, flags, expires):
        b = self.arena.b
        dreams = getattr(b, "dreams", None)
        if dreams and (key in dreams.active or key in dreams.immune):
            return False
        if not super().attach_sleep(frame, key, flags, expires):
            return False
        self.sleeps[key] = expires
        if dreams:
            dreams.sleep(frame, key, expires, source=self.uid, record=False)
        else:
            b.sleep(frame, key, b.sleep_deadline(key))
        return True

    def end_sleep_buff(self, frame, key, reason):
        # necras_s_2 carries both the SLEEPING combo and periodic damage.
        # Removing it doesn't despawn the lasso projectile.
        if key in self.sleeps:
            self.sleeps.pop(key)
            if key in self.links:
                self.links[key]["effect_ended"] = True
                self.log("tether_effect_ended", frame, target=key, reason=reason)
                self.world.note_mount(key, frame, "necras_buff_ended_keep_lasso_projectile")

    def unlink(self, frame, key):
        self.links.pop(key)
        if self.sleeps.pop(key, None) is not None:
            b = self.arena.b
            dreams = getattr(b, "dreams", None)
            if dreams:
                dreams.release_source(frame, key, self.uid)
            elif b.sleep_deadline(key) > frame:
                b.sleep(frame, key, b.sleep_deadline(key))
            else:
                self.sleeping.discard(key)
                self.wake_sleep(frame, key)
        self.log("tether_end", frame, target=key)
