"""Ordinary operator card redeployment and protection on successful placement."""
from dataclasses import dataclass

from arkengine.frames import FPS


def redeploy_frames(respawn_q32: int, step_q32: int) -> int:
    """Deck ticks from a successful withdrawal to ordinary card availability.

    V080 Card.OnRecycle sets COOLDOWN after this frame's deck tick. Card.OnTick
    switches to READY when PeriodicTimer.Update first subtracts to zero or below.
    Even a zero period needs the next deck tick for this state transition.
    """
    if step_q32 <= 0:
        raise ValueError("再部署倒计时需要正的逻辑帧步长")
    return max(1, (respawn_q32 + step_q32 - 1) // step_q32)


@dataclass(frozen=True)
class ManualDeploymentProtection:
    committed_frame: int

    def __post_init__(self):
        if type(self.committed_frame) is not int or self.committed_frame < 0:
            raise ValueError('Expected a nonnegative deployment frame')

    def active_at(self, frame):
        if type(frame) is not int or frame < self.committed_frame:
            raise ValueError('Query this placement only at or after its commit')
        return frame - self.committed_frame < FPS

    def enemy_selectable(self, frame, *, otherwise_selectable):
        if type(otherwise_selectable) is not bool:
            raise TypeError('Expected the result of other selection rules')
        return not self.active_at(frame) and otherwise_selectable

    def filter_damage(self, frame, incoming):
        """Filter already-resolved nonnegative damage, not healing or HP costs."""
        if type(incoming) is not int or incoming < 0:
            raise ValueError('Expected nonnegative damage in raw engine units')
        return 0 if self.active_at(frame) else incoming
