"""Connect seed experiments to the normal stage dispatcher and its native frame loops."""
from copy import deepcopy
from dataclasses import dataclass, field
from hashlib import sha256
import json
import pickle

from arkengine.battle_features import CheckpointFeatures, FEATURE_NAMES, enemy_health, final_remaining_effective_hp
from arkengine.battle_random import battle_observer
from arkengine.battle_snapshot import snapshot
from arkengine.caster_catalog import MORPHEUS_NAMES
from arkengine.caster_prefabs import _json_values
from arkengine.caster_stage import run_caster_stage
from arkengine.caster_start import trace_manual_inputs
from arkengine.input_readiness import InputReadiness, stage_readiness
from arkengine.opening_scene import PinnedTables
from arkengine.recal_battle import RecalBattle
from arkengine.recal_variants import _TimingBattle
from arkengine.replay_scope import combat_scope
from arkengine.report_time import annotate_stage_times
from arkengine.v080_tables import V080Tables
from .light_model import regression_band, score
from .run_caster_seeds import seed_row, stage_input_receipts
from collections import Counter, defaultdict


@dataclass
class Settings:
    prefix: bool = True
    cutoff: int | None = None  # inclusive last frame to share
    interval: int = 300
    milestones: tuple = ()
    checkpoints: bool = False
    pruner: dict | None = None
    threshold: float = .005
    primary: str | None = None
    key_enemies: tuple = ()
    inputs: bool = False
    manual_receipts: bool = False  # 只保留当帧回执，不建立全轴就绪观察器
    digest: bool = False
    shadow_pruners: dict = field(default_factory=dict)
    max_rem_hp: float = .25
    max_leaks: int = 0
    leak_margin: float = .5
    min_progress: float = .30
    min_frame: int | None = None
    shadow_audit: dict | None = None


def tables_for(request):
    morpheus = any(str(p.get("operator", p.get("operator_id"))).strip().casefold() in MORPHEUS_NAMES
                   for p in request["squad"])
    return V080Tables() if morpheus else PinnedTables()


class _Pruned(Exception):
    pass


class _AtBoundary(Exception):
    pass


def prune_rule(model, settings):
    if model.get("objective") == "regression":
        if model.get("target") == "remaining-hp":
            return ">", settings.max_rem_hp
        if model.get("target") == "leaks":
            return ">", settings.max_leaks + settings.leak_margin
        raise ValueError("不支持的剪枝回归目标")
    return "<", settings.threshold


def prune_signal(model, sample, settings):
    if (sample["frame"]<settings.min_frame if settings.min_frame is not None else sample["features"][0]<settings.min_progress):
        return None
    prediction = score(model, sample["features"])
    comparison, threshold = prune_rule(model, settings)
    if comparison == ">":
        calibration = model.get("calibration")
        margin = 0.
        if calibration and calibration.get("method")=="split_trajectory_max_residual":
            margin=calibration["margin"]
            if margin is None:
                return None
        elif calibration:
            bucket, cell = regression_band(sample["features"][0], prediction, calibration.get("prediction_width", 1.))
            entry = calibration.get("cells", {}).get(cell)
            margin = entry["margin"] if entry else calibration["margins"][bucket]
        if prediction-margin > threshold:
            return dict(frame=sample["frame"], prediction=prediction, decision_value=prediction-margin)
    elif prediction < threshold:
        return dict(frame=sample["frame"], prediction=prediction)
    return None


class Monitor:
    def __init__(self, config, plan, capture):
        self.config, self.plan, self.capture = config, plan, capture
        self.battle = self.first = self.frame = self.seeking = None
        self.samples, self.used = [], []
        self.pruned = self.in_factory = self.unclocked_draw = False
        self.readiness = self.probability = None
        self.recipients = set()
        self.snapshot_failures = {}
        self.shadow_signals = {}
        self.saw_checkpoint = False

    def draw(self):
        if self.first is None:
            if self.in_factory:
                self.first = self.frame if self.frame is not None else 0
            else:
                self.unclocked_draw = True

    def before_frame(self, battle, frame):
        self.frame = frame
        if self.seeking == frame:
            self.save(battle)
            raise _AtBoundary
        if self.capture and self.key not in self.snapshot_failures and self.first is None and frame in self.anchors:
            self.save(battle)

    def save(self, battle):
        try:
            self.saved = (snapshot(battle), list(self.samples), deepcopy(self.readiness))
        except (pickle.PicklingError, AttributeError, TypeError) as exc:
            self.snapshot_failures[self.key] = f"{type(battle).__name__}: {exc}"
            self.saved = None

    def consider(self, sample):
        self.samples.append(sample)
        if self.config.pruner:
            signal = prune_signal(self.config.pruner, sample, self.config)
            if signal is not None:
                self.probability = signal["prediction"]
                self.pruned = True
                self.frame = signal["frame"]
                raise _Pruned
        if self.config.shadow_pruners:
            self.saw_checkpoint = True
            for name, model in self.config.shadow_pruners.items():
                if name not in self.shadow_signals:
                    signal = prune_signal(model, sample, self.config)
                    if signal is not None:
                        self.shadow_signals[name] = signal

    def after_frame(self, battle, frame):
        if not self.measure or not (frame in self.config.milestones or frame > 0 and frame % self.config.interval == 0):
            return
        if self.features is None:
            self.features = CheckpointFeatures(battle, self.config.primary)
        self.consider(dict(frame=frame, features=self.features.vector(battle, frame)))

    def new_battle(self, cls, tables, request, args):
        if cls is RecalBattle and self.config.inputs:
            battle = _TimingBattle(tables, request)
            battle.watched_frames = set(battle.actions)
            battle.watched_gauges = self.readiness.skills
            battle.watched_deployments = self.readiness.deployments
            battle.input_states = defaultdict(list)
            battle.sp_ready_since, battle.deployable_since = {}, {}
            return battle
        return cls(tables, request, *args)

    def run_battle(self, cls, tables, request, args):
        # Ordinary stages may rebuild their wave queue at a larger horizon or with new releases.
        # A changed release schedule is a distinct simulation and cannot reuse that prefix.
        key = (cls.__name__, request.get("end_frame"), tuple(sorted(args[0].items())) if args else ())
        self.key = key
        self.in_factory = True
        self.battle = self.first = self.frame = self.saved = self.features = None
        if self.unclocked_draw:
            self.first = 0
        self.samples = []
        self.readiness = InputReadiness(request["actions"]) if self.config.inputs else None
        token = stage_readiness.set(self.readiness)
        try:
            if key in self.plan and not self.unclocked_draw:
                saved, samples, ready = self.plan[key]
                self.battle = saved.restore(tables, battle_seed=request["battle_random_seed"])
                self.used.append(saved.next_frame-1)
                self.readiness = deepcopy(ready)
                stage_readiness.set(self.readiness)
                for sample in samples:
                    self.consider(sample)
            else:
                self.battle = self.new_battle(cls, tables, request, args)
            battle = self.battle
            self.measure = (self.config.checkpoints or self.config.pruner or self.config.shadow_pruners) and not (
                hasattr(battle, "world") and battle.world.schedule.get("pending"))
            self.anchors = set()
            if self.capture and self.first is None:
                spawns = battle.spawn_counts if hasattr(battle, "world") else battle.spawns
                hint = min(spawns, default=request.get("end_frame") or 0)
                if request.get("end_frame") is not None:
                    hint = min(hint, request["end_frame"])
                if self.config.cutoff is not None:
                    hint = min(hint, self.config.cutoff+1)
                self.anchors = {hint, *(a["frame"] for a in request["actions"] if a["frame"] < hint)}
            result = battle.run()
            if self.capture and self.saved and not self.unclocked_draw:
                if self.first is None and (self.config.cutoff is None or self.config.cutoff >= battle.frame):
                    self.save(battle)
                else:
                    target = self.first if self.first is not None else battle.frame
                    if self.config.cutoff is not None:
                        target = min(target, self.config.cutoff+1)
                    if self.saved[0].next_frame != target:
                        self.refine(tables, target)
                if self.saved:
                    self.plan[key] = self.saved
            return result
        except _Pruned:
            if self.capture and self.saved and not self.unclocked_draw:
                self.plan[key] = self.saved
            raise
        finally:
            self.in_factory = False
            stage_readiness.reset(token)

    def refine(self, tables, target):
        # An earlier deployment can draw between an input and the first spawn. Replay only
        # the uncaptured tail of the deterministic interval to obtain the exact boundary.
        old_readiness, old_samples, old_frame = self.readiness, self.samples, self.frame
        saved, samples, ready = self.saved
        branch = saved.restore(tables)
        self.seeking, self.samples, self.readiness = target, list(samples), deepcopy(ready)
        token = stage_readiness.set(self.readiness)
        try:
            branch.run()
            raise RuntimeError("回放未到达已观测的随机数边界")
        except _AtBoundary:
            pass
        finally:
            stage_readiness.reset(token)
            self.seeking = None
            self.samples, self.readiness, self.frame = old_samples, old_readiness, old_frame


def input_records(scene, result, monitor):
    actions = scene["actions"]
    slots, watches = Counter(), []
    for action in actions:
        f = action["frame"]
        watches.append([(f, slots[f])])
        slots[f] += 1
    if isinstance(monitor.battle, _TimingBattle):
        records = [monitor.battle.input_states[f][i].copy() if i < len(monitor.battle.input_states[f])
                   else dict(frame=f, status="not_reached") for [(f, i)] in watches]
        bars = [e.get("cost_bar", {}) for e in result["events"] if e["kind"] == "player_input"]
        for record, bar in zip(sorted((r for r in records if r["status"] != "not_reached"),
                                      key=lambda r: r["frame"]), bars):
            record["integer_cost"] = (bar.get("frame_in_cycle") == 0 or bar.get("stopped_at_cap", False))
        return records
    records = [r for [r] in stage_input_receipts(scene, result, watches)]
    for r in records:
        if monitor.readiness:
            key = r["frame"], r["operator_id"], r["kind"]
            r.update(monitor.readiness.receipts.get(key, {}))
            bar = monitor.readiness.cost_bars.get(key, {})
            r["integer_cost"] = bar.get("frame_in_cycle") == 0 or bar.get("stopped_at_cap", False)
    return records


def failure_metrics(result, battle, key_enemies):
    health = {k: (uid, rank, min(1., hp/m)) for k, uid, rank, hp, m in enemy_health(battle)} if battle else {}
    escapes = result.get("escapes")
    if escapes is None:
        escapes = [dict(instance=e.get("target", e.get("instance_id", e.get("enemy"))),
                        frame=e["frame"], enemy=e.get("enemy"))
                   for e in result.get("events", ()) if e.get("kind") == "enemy_escaped"]
    leaks = []
    for e in escapes:
        k = e.get("instance", e.get("target", e.get("id")))
        uid, _, ratio = health.get(k, (e.get("enemy", k), None, None))
        leaks.append(dict(frame=e["frame"], instance=k, enemy=uid, hp_ratio=ratio))
    if key_enemies:
        ratios = [r for k, (uid, _, r) in health.items() if uid in key_enemies or k in key_enemies]
    else:
        ratios = [r for _, rank, r in health.values() if rank == "BOSS"]
        if not ratios:
            ratios = [r for _, rank, r in health.values() if rank == "ELITE"]
        if not ratios:
            ratios = [l["hp_ratio"] for l in leaks if l["hp_ratio"] is not None]
    return leaks, sum(ratios)/len(ratios) if ratios else None


def missing_stage_rules(stage, rules, selected):
    """主图未点指标时不强求词条事件。只要选过指标，就必须有对应的正式回执。"""
    native = {"crisis_v2_04-01": ("arclight_native_wave_gravity_and_hostiles", "arclight_contract"),
              "crisis_v2_05-01": ("dimo_native_waves_and_print", "dimo_contract")}
    if stage not in native:
        return []
    wave, contract = native[stage]
    return [k for k in ([wave, contract] if selected else [wave]) if k not in rules]


def run_seed(request, pair, settings, plan, *, capture=False, tables=None, inspect_result=None,
             monitor_factory=Monitor):
    tables = tables or tables_for(request)
    tables.begin_scene()
    scene = dict(request, battle_random_seed=pair[0], map_random_seed=pair[1])
    monitor = monitor_factory(settings, plan, capture)
    with battle_observer.set(monitor), trace_manual_inputs.set(settings.inputs or settings.manual_receipts):
        try:
            result = run_caster_stage(tables, scene)
        except _Pruned:
            result = dict(stop="pruned", through_frame=monitor.frame, support_only_allies=sorted(monitor.recipients),
                          events=[e for e in monitor.battle.events if e["frame"] <= monitor.frame])
        except (ValueError, KeyError) as exc:
            result = dict(error=str(exc))
    scope = combat_scope(tables, scene, result)
    row = seed_row(*pair, result)
    if monitor.pruned:
        row.update(outcome="pruned", prediction=monitor.probability)
    if settings.shadow_pruners:
        row.update(shadow_signals=monitor.shadow_signals, saw_checkpoint=monitor.saw_checkpoint)
    row.update(stage_id=request["stage_id"],stop=result.get("stop",result.get("status")),
               pruned=monitor.pruned, first_rng_frame=monitor.first, snapshot_frames=monitor.used,
               frame_hooks=monitor.battle is not None, combat_unresolved=scope["combat_unresolved"],
               support_only=[a["operator_id"] for a in scope["operators"] if a["participation"] == "support_only"],
               applied_rules=[a["rule"] for a in scope["applied_rules"]], scope_status=scope["status"])
    if row["outcome"] in ("win", "loss"):
        critical_fallback = "base_receiver_and_route_without_special_enemy_actions" in row["applied_rules"]
        selected = any(request.get(k) for k in ("crisis_rune_ids", "contract_ids", "rune_ids"))
        missing = missing_stage_rules(request["stage_id"], row["applied_rules"], selected)
        if missing:
            row["missing_rules"] = missing
        if (row["combat_unresolved"] or row["support_only"] or critical_fallback or missing or scope["status"] == "scenario_inputs" or
                request["stage_id"] in ("crisis_v2_04-01", "crisis_v2_05-01") and scope["status"]!="observed" or
                row["outcome"] == "win" and scope["status"] != "observed"):
            row.update(projected_outcome=row["outcome"], outcome="unsettled",
                       reason="formal_combat_scope_unverified")
    if not row["frame_hooks"]:
        row["evaluation_mode"] = "from_f0_without_checkpoint_hooks"
    elif monitor.snapshot_failures:
        row["snapshot_fallbacks"] = list(monitor.snapshot_failures.values())
    if monitor.pruned and monitor.battle:
        # No later/replayed state is used to label a pruned checkpoint.
        row["remaining_life"] = monitor.samples[-1]["features"][1]
    if settings.inputs and not monitor.pruned and "error" not in result:
        row["input_records"] = input_records(scene, result, monitor)
    if settings.digest and not monitor.pruned:
        payload = dict(result, combat_scope=scope)
        annotate_stage_times(payload)
        raw = json.dumps(_json_values(payload), ensure_ascii=False, sort_keys=True, allow_nan=False, separators=(",", ":"))
        row["replay_sha256"] = sha256(raw.encode()).hexdigest()
    leaks, ratio = failure_metrics(result, monitor.battle, settings.key_enemies) if not monitor.pruned else ([], None)
    row.update(leaks=leaks, key_enemy_hp_ratio=ratio)
    row["final_remaining_hp_ratio"] = (final_remaining_effective_hp(monitor.battle)
        if monitor.battle is not None and row["outcome"] in ("win", "loss") else None)
    if inspect_result is not None:
        inspect_result(row, result, monitor.battle, scope)
    return row, monitor.samples
