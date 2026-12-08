"""Read-only timing observations at the player input phase of ordinary stages."""
from contextvars import ContextVar


stage_readiness = ContextVar("stage_readiness", default=None)


class InputReadiness:
    def __init__(self, actions):
        self.deployments = {(a["operator_id"], a["row"], a["col"]): a for a in actions
                            if a.get("kind", "deploy") == "deploy" and {"operator_id", "row", "col"} <= a.keys()}
        self.skills = {a["operator_id"] for a in actions if a.get("kind") == "skill" and "operator_id" in a}
        self.since = {}
        self.receipts = {}
        self.cost_bars = {}

    def observe(self, key, frame, available):
        if available:
            self.since.setdefault(key, frame)
        else:
            self.since.pop(key, None)

    def record(self, frame, uid, kind, key, field):
        self.receipts[frame, uid, kind] = {field: self.since.get(key)}
