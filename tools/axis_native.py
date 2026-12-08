"""为编辑器读取正式入口的帧状态。技能试按使用独立状态，不消耗本局 RNG。"""
from collections import defaultdict
from types import SimpleNamespace

from arkengine.arclight_battle import ArclightBattle
from arkengine.arclight_scene import STAGE, load_scene
from arkengine.battle_random import battle_observer
from arkengine.caster_catalog import MORPHEUS_NAMES, resolve_caster_loadout
from arkengine.caster_stage import run_caster_stage
from arkengine.opening_replay import _run_with_vent_removals
from arkengine.natural_cost import NaturalCostClock
from arkengine.opening_scene import PinnedTables, load_opening_scene, ordinary_fragment_anchor
from arkengine.recal_battle import RecalBattle
from arkengine.recal_scene import STAGE_ID, load_recal_scene
from arkengine.stage_deployment import RangedReentries
from arkengine.v080_tables import V080Tables
from tools.axis_document import Choice, Piece, Tile, View, MORPH, NECRAS, SUMMONS, conditional_choices, cooldown_text, number, prefix


REASONS = {"sp_not_ready":"技力不足", "insufficient_sp":"技力不足", "skill_active":"技能持续中",
           "inactive_or_busy":"干员尚未就绪或忙碌", "not_deployed":"目标未在场", "no_skill":"无手动技能",
           "passive_skill":"被动技能", "no_sleep_target":"没有可选的沉睡目标", "deployment_limit":"部署位已满",
           "tile_unavailable":"格子不可用", "tile_occupied":"格子已占用", "illegal_tile":"地形不符或禁部署",
           "insufficient_dp":"费用不足", "insufficient_cost":"费用不足", "card_unavailable":"部署卡不可用",
           "unsupported_shared_skill":"此技能尚未接入该图", "skill_while_active":"技能持续中"}


def skill_lock(handler, status):
    gauge = getattr(getattr(handler,"gauge",None),"state",None) or getattr(handler,"sp",None)
    points,cost = getattr(gauge,"points",None),getattr(gauge,"cost",None)
    reason=status.removeprefix("拒绝 · ")
    reason=REASONS.get(reason,reason)
    if getattr(handler,"cast",None) or getattr(handler,"chant",None) or reason=="技能持续中":
        reason="正在施放或吟唱"
    elif points is not None and cost is not None and points<cost:
        reason=f"技力 {points:g}/{cost:g}，还差 {cost-points:g}"
    elif reason in ("未确认","skill_rejected","skill_button_rejected"):
        reason="此帧按键未受理"
    return "开技不可用 · "+reason


def result_label(events):
    for e in events:
        k = e["kind"]
        if k in ("servant_withdraw_skipped", "servant_withdraw_missed"):
            return "跳过 · 该格无目标"
        if "rejected" in k or k == "skill_while_active":
            why=str(e.get("reason", k))
            return "拒绝 · " + REASONS.get(why,why)
        if k == "skill_button" and e.get("outcome", "").startswith(("rejected", "insufficient")):
            return "拒绝 · " + e["outcome"]
    for e in events:
        k = e["kind"]
        if k in ("deploy", "deployment", "deployed", "withdraw", "relay_deploy", "relay_withdraw",
                 "chant_start", "skill_pressed", "trigger_skill", "skill_cast", "volcano_cast", "iris_cast",
                 "kalton_leave", "servant_leave") or k.endswith(("_skill_start", "_skill_end")):
            return "已执行"
        if k in ("skill_button", "trigger_delivery") and (e.get("cast_frame") is not None or
                e.get("outcome", "").startswith(("cast_", "discarded"))):
            return "已执行"
    return "未确认"


class Observe:
    """保留正式入口最后一次波次排程所使用的实例。"""
    def __init__(self, target):
        self.target = target
        self.kernel = None
        self.saved = None

    def run_battle(self, cls, tables, request, args):
        self.saved = None
        self.kernel = cls(tables, request, *args)
        return self.kernel.run()

    def draw(self): pass
    def before_frame(self, battle, frame): pass
    def after_frame(self, battle, frame):
        if frame == self.target and frame < battle.request["end_frame"]:
            self.saved = battle.snapshot()


def field_grid(scene):
    banned = {(r["row"], r["col"]) for r in scene.level.get("tilesDisallowToLocate") or []}
    matrix = scene.level["mapData"]["map"]
    grid = {}
    labels = {"tile_start":"红门", "tile_end":"蓝门", "tile_grvtybtn":"压力板", "tile_flystart":"空降点",
              "tile_hole":"地穴", "tile_ristar_road":"滑轨", "tile_ristar_road_forbidden":"滑轨"}
    for r in range(len(matrix)):
        for c in range(len(matrix[0])):
            t = scene.tile(r, c)
            surface = "high" if t["heightType"] == "HIGHLAND" else "ground"
            if t["tileKey"] in ("tile_empty", "tile_hole"):
                surface = "void"
            grid[r, c] = Tile(surface, (r,c) in banned or t["tileKey"].endswith("_forbidden") or t["tileKey"]=="tile_forbidden", labels.get(t["tileKey"], ""),
                              t["buildableType"] != "NONE" and t.get("playerSideMask","ALL")=="ALL")
    return grid


class NativeMap:
    def __init__(self, data):
        self.data = data
        self.stage = data["stage_id"]
        picks = [p.get("operator", p.get("operator_id")) for p in data["squad"]]
        modern = data.get("version") == "V080" or any(str(p).strip().casefold() in MORPHEUS_NAMES for p in picks)
        self.t = V080Tables() if modern else PinnedTables()
        self.t.begin_scene()
        self.shared = self.stage in (STAGE, STAGE_ID)
        if self.stage == STAGE:
            self.scene = load_scene(self.t, data)
        elif self.stage == STAGE_ID:
            self.scene = load_recal_scene(self.t, self.stage, data.get("recal_rune_ids"))
        else:
            self.scene = load_opening_scene(stage_id=self.stage, tables=self.t)
        self.title = " ".join(s for s in (self.scene.stage.get("code"),self.scene.stage.get("name")) if s)
        self.grid = field_grid(self.scene)
        self.names = {k:u["name"] for k,u in self.t.read("excel/character_table.json").items()}
        self.squad_ids = [p if p in self.names else resolve_caster_loadout(self.t, p, pick.get("skill"))["operator_id"]
                          for p, pick in zip(picks, data["squad"])]
        self.limit = data.get("end_frame")
        self._last = None
        self._observed = None

    def _pieces(self, b):
        pieces = []
        for n, item in enumerate(self.scene.predefines):
            key = item["inst"]["characterKey"]
            p = item["position"]
            direction = getattr(getattr(b,"fields",None),"direction", item.get("direction",""))
            pieces.append(Piece(f"preset{n}", self.names.get(key,key), (p["row"],p["col"]), "device", direction=direction))
        if isinstance(b, RecalBattle):
            for key, actor in b.operators.items():
                pieces.append(Piece(key,self.names.get(actor.uid,actor.uid),(actor.row,actor.col),
                                    "operator" if actor.uid in b.cards else "device", direction=actor.direction, unit=actor.uid))
                groups = getattr(actor.handler,"kaltons",None)
                if groups:
                    pieces.extend(Piece(k,SUMMONS[MORPH],tuple(v["position"]),"summon",MORPH)
                                  for k,v in groups.live.items())
                if hasattr(actor.handler,"active_relay_cells"):
                    for k,v in actor.handler.field.card.active.items():
                        pieces.append(Piece(k,"中继器",(v["row"],v["col"]),"device",actor.uid,v["direction"]))
            return pieces
        if b is not None:
            for uid,v in b.orders.placed.items():
                pieces.append(Piece(uid,self.names.get(uid,uid),(v["row"],v["col"]),"operator", direction=v.get("direction","")))
            for attr, owner in (("kaltons", MORPH), ("servants", NECRAS)):
                for key,v in getattr(getattr(b,attr,None),"live",{}).items():
                    pos = v.get("position") or b.blockers[key].manager.position
                    pieces.append(Piece(key,SUMMONS[owner],tuple(pos),"summon",owner))
        return pieces

    def _trial(self, battle, command):
        branch = battle.snapshot().restore(battle.tables)
        start = len(branch.events)
        if isinstance(branch, RecalBattle):
            branch.player(command)
        else:
            branch.player_action(branch.frame,command)
        return result_label(branch.events[start:])

    def _menu(self, b, cell, pieces):
        if cell not in self.grid:
            return [], {}
        r,c = cell
        shared = isinstance(b, RecalBattle)
        choices = []
        locks = {}
        roster = [*b.cards, *b.scene.recal.token_cards] if shared else b.orders.field.initial["cards"]
        for uid in roster:
            probe = dict(operator_id=uid, frame=b.frame, row=r, col=c, direction="RIGHT")
            if shared:
                card, _, _, _, reason = b.deployment_terms(probe)
                if not reason:
                    try: b.factory(uid,card)
                    except ValueError: continue
            else:
                overlap = getattr(b, "overlap_at", lambda a: None)(probe)
                reason = uid in b.orders.placed or b.orders.field.placement_rejection(probe,b.frame,allow_overlap=overlap is not None)
            name=self.names.get(uid,uid)
            deployed=uid in b.operators if shared else uid in b.orders.placed
            if not reason:
                choices.append(Choice(uid,self.names.get(uid,uid),"deploy"))
            elif not deployed:
                ready=b.ready_at.get(uid,0) if shared else b.orders.field.available_after.get(uid,0)
                if ready>b.frame:
                    locks[name]=cooldown_text(b.frame,ready)
                elif reason in ("insufficient_dp","insufficient_cost"):
                    dp=b.dp if shared else b.orders.field.dp
                    price=b.deployment_terms(probe)[2] if shared else b.orders.field.deployment_cost(uid)
                    locks[name]=f"部署不可用 · 现有 {dp} 费，还差 {price-dp} 费"
                else:
                    locks[name]="部署不可用 · "+REASONS.get(reason,str(reason))
        for p in pieces:
            if p.cell != cell or p.kind == "summon" or p.key.startswith("preset"):
                continue
            if shared and p.key in b.operators:
                actor = b.operators[p.key]
                uid = actor.uid
                extra = {"instance_id": p.key} if uid != p.key else {}
            elif not shared and p.key in b.orders.placed:
                uid,extra = p.key,{}
            else:
                if shared and p.owner and p.name == "中继器":
                    choices.append(Choice(p.owner,p.name,"relay_withdraw",{"relay":p.key}))
                continue
            choices.append(Choice(uid,p.name,"withdraw",extra))
            if shared or uid in b.action_operators:
                status=self._trial(b,dict(kind="skill",operator_id=uid,**extra))
                if status=="已执行":
                    choices.append(Choice(uid,p.name,"skill",extra))
                else:
                    handler=actor.handler if shared else getattr(b,"actors",{}).get(uid,b)
                    card=b.cards.get(uid,{}) if shared else b.world.cards.get(uid,{})
                    trigger=card.get("skill_row",{}).get("skillType")
                    locks[p.name]=("开技不可用 · 自动或被动技能" if trigger in ("AUTO","PASSIVE")
                                   else skill_lock(handler,status))
            else:
                locks[p.name]="开技不可用 · 此干员的开技未接入当前执行器"
        if shared and not self.grid[cell].banned:
            for actor in b.operators.values():
                if not hasattr(actor.handler,"active_relay_cells"):
                    continue
                key = f"relay-{r}-{c}"
                if self._trial(b,dict(kind="relay_deploy",operator_id=actor.uid,relay=key,row=r,col=c,direction="RIGHT"))=="已执行":
                    choices.append(Choice(actor.uid,"中继器","relay_deploy",{"relay":key}))
        choices.extend(conditional_choices(pieces, cell))
        return choices, locks

    def _receipts(self, actions, events, through):
        same = defaultdict(list)
        for i,a in actions:
            if a["frame"] <= through:
                same[a["frame"]].append((i,a))
        out = {}
        groups = defaultdict(list)
        for e in events:
            if e.get("frame") in same:
                groups[e["frame"]].append(e)
        for f, batch in same.items():
            rows = groups[f]
            markers = [j for j,e in enumerate(rows) if e["kind"] == "player_input"]
            token_rows = [e for e in rows if e["kind"] in ("servant_withdraw_skipped","servant_withdraw_missed",
                          "servant_withdraw_rejected") or e["kind"] in ("kalton_leave","servant_leave") and e.get("reason")=="manual"]
            if len(markers) == len(batch):
                for (i,a),end,start in zip(batch,markers,[-1,*markers]):
                    span = rows[start+1:end]
                    if a.get("kind") == "servant_withdraw":
                        span = [e for e in span if e in token_rows]
                    else:
                        span = [e for e in span if e.get("operator_id",a.get("operator_id"))==a.get("operator_id")]
                    out[i] = result_label(span)
            else:
                for i,a in batch:
                    uid = a.get("operator_id")
                    kind = a.get("kind","deploy")
                    relevant = [e for e in rows if e.get("operator_id",uid)==uid]
                    if kind == "servant_withdraw":
                        target = (a.get("row"),a.get("col"))
                        for j,e in enumerate(token_rows):
                            owner=e.get("operator_id") or {"kalton_leave":MORPH,"servant_leave":NECRAS}.get(e["kind"])
                            pos=tuple(e.get("position") or (e.get("row"),e.get("col")))
                            if (uid is None or owner is None or owner==uid) and (
                                    pos==target or a.get("servant") is not None and a["servant"]==e.get("servant")):
                                out[i]=result_label([token_rows.pop(j)])
                                break
                        else:
                            out[i]="未确认"
                        continue
                    elif kind == "deploy":
                        relevant = [e for e in relevant if "deploy" in e["kind"]]
                    elif kind == "withdraw":
                        relevant = [e for e in relevant if "withdraw" in e["kind"]]
                    else:
                        relevant = [e for e in relevant if "skill" in e["kind"] or "cast" in e["kind"]]
                    out[i] = result_label(relevant)
        return out

    def _economy(self, q, f, cell, indexed, combat):
        # Older specialist handlers expose receipts; the opening executor supplies their native DP clock.
        clock = {"fragment_start_frame":ordinary_fragment_anchor(self.t,self.stage), "cost_input_order":"cost_before_input",
                 "spawn_schedule":"native_wave", **q.get("clock",{})}
        req = dict(stage_id=self.stage, squad=q["squad"], actions=[], end_frame=0, clock=clock)
        rep = _run_with_vent_removals(req,tables=self.t,wave_releases={},combat_clock=True)
        pieces = self._pieces(None)
        confirmed = set()
        deaths = defaultdict(list)
        for e in combat.get("events", ()):
            uid = e.get("operator_id") or combat.get("operator_id")
            k = e["kind"]
            if k in ("deploy","deployed","deployment","ally_deployed"):
                confirmed.add((e["frame"],uid,"deploy"))
            elif k in ("withdraw","withdrawn"):
                confirmed.add((e["frame"],uid,"withdraw"))
            elif k in ("operator_defeated","ally_defeated","operator_death"):
                deaths[e["frame"]].append(uid)
        for place in combat.get("deployments") or [combat.get("deployment") or {}]:
            if "frame" in place and "row" in place:
                confirmed.add((place["frame"],place.get("operator_id") or combat.get("operator_id"),"deploy"))
        accepted = [a for _,a in indexed if (a["frame"],a.get("operator_id"),a.get("kind","deploy")) in confirmed]
        cards = {uid:resolve_caster_loadout(self.t,uid,**{k:v for k,v in row.items()
                 if k in ("skill","module","module_level","level","elite","potential","skill_level")})
                 for uid,row in rep["initial"]["cards"].items()}
        orders = RangedReentries(self.t,rep,SimpleNamespace(operator=None,scene=self.scene,cards=cards),
                                 {"actions":accepted},-1)
        for tick in sorted(deaths):
            if tick>f: break
            orders.advance(tick-1,[])
            for uid in deaths[tick]: orders.leave(tick,uid,manual=False)
        orders.advance(f,[])
        field=orders.field
        units={uid:Piece(uid,self.names.get(uid,uid),(p["row"],p["col"]),"operator",direction=p["direction"])
               for uid,p in orders.placed.items()}
        pieces.extend(units.values())
        choices, locks = [], {}
        if cell in self.grid:
            for uid in field.initial["cards"]:
                if uid in units: continue
                name=self.names.get(uid,uid)
                reason=field.placement_rejection(dict(row=cell[0],col=cell[1],operator_id=uid),f)
                if not reason: choices.append(Choice(uid,name,"deploy"))
                elif field.available_after.get(uid,0)>f: locks[name]=cooldown_text(f,field.available_after[uid])
                elif reason=="insufficient_cost": locks[name]=f"部署不可用 · 还差 {field.deployment_cost(uid)-field.dp} 费"
                else: locks[name]="部署不可用 · "+REASONS.get(reason,reason)
            for uid,p in units.items():
                if p.cell == cell:
                    choices.append(Choice(uid,p.name,"withdraw"))
                    candidate=dict(frame=f,operator_id=uid,kind="skill")
                    try:
                        trial=run_caster_stage(self.t,dict(q,actions=sorted([*q["actions"],candidate],key=lambda a:a["frame"])))
                    except (ValueError,KeyError):
                        locks[p.name]="开技不可用 · 此帧的按键未获执行器确认"
                        continue
                    events = [e for e in trial.get("events",()) if e.get("frame")==f and e.get("operator_id",uid)==uid
                              and ("skill" in e["kind"] or "cast" in e["kind"])]
                    status=result_label(events)
                    if status=="已执行": choices.append(Choice(uid,p.name,"skill"))
                    else: locks[p.name]=skill_lock(None,status)
            choices.extend(conditional_choices(pieces,cell))
        return View(f,self.grid,pieces,field.timer.bar(field.dp,field.cap),choices,self._receipts(indexed,combat.get("events",[]),f),
                    "部署与费用回放 · 专项执行入口",locks=locks)

    def view(self, frame, cell=None, before=None):
        f = number(frame,"逻辑帧")
        if self.limit is not None: f=min(f,self.limit)
        if not self.data["squad"]:
            opts=self.scene.level["options"]
            config=self.data.get("clock",{})
            clock=NaturalCostClock(opts["costIncreaseTime"],self.t.fixed_timestep(),
                                   config.get("cost_model","native_q32"),config.get("first_cost_frame"))
            dp,cap=opts["initialCost"],opts["maxCost"]
            if dp < cap:
                dp=min(cap,dp+clock.advance_ticks(min(f,clock.credit_frame(cap-dp))))
            return View(f,self.grid,self._pieces(None),clock.bar(dp,cap),[],{},"空编队预览 · 可添加干员")
        indexed = prefix(self.data["actions"],f,before)
        # Keep later inputs for look-ahead mechanics such as the second chant button.
        acts = [a for i,a in enumerate(self.data["actions"]) if i!=before and (a["frame"]!=f or before is None or i<before)]
        q = dict(self.data,actions=acts,end_frame=f)
        if self.shared:
            if before is None and self._last is not None and self._last.frame <= f:
                b = self._last
            else:
                cls = ArclightBattle if self.stage==STAGE else RecalBattle
                b = cls(self.t,q)
            b.advance(f)
            if before is None: self._last=b
        else:
            # Preserve inputs used for dispatch and skills that inspect later presses.
            # The final wave-scheduling pass owns the returned state at the seek frame.
            q["end_frame"] = max([f, *(a["frame"] for a in acts)])
            if self._observed is not None and self._observed[:2] == (f,before):
                _,_,b,report = self._observed
            else:
                observer = Observe(f)
                token = battle_observer.set(observer)
                try:
                    report = run_caster_stage(self.t,q)
                finally:
                    battle_observer.reset(token)
                b = observer.saved.restore(self.t) if observer.saved else observer.kernel
                self._observed = (f,before,b,report)
            if b is None:
                return self._economy(q,min(f,report.get("through_frame",f)),cell,indexed,report)
        pieces = self._pieces(b)
        clock,dp,cap = (b.clock,b.dp,b.cap) if self.shared else (b.orders.field.timer,b.orders.field.dp,b.orders.field.cap)
        ended = bool(b._terminal)
        choices,locks = ([],{}) if ended else self._menu(b,cell,pieces)
        return View(b.frame,self.grid,pieces,clock.bar(dp,cap),choices,self._receipts(indexed,b.events,b.frame),
                    "整局已结算" if ended else "引擎实算",ended,locks)
