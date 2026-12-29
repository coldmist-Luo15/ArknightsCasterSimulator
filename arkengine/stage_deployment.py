"""Player card stock, deployment slots and the natural cost clock on a live stage."""
from collections import defaultdict

from .deployment import redeploy_frames
from .fixed import ONE
from .input_readiness import stage_readiness
from .volley_damage import _raw_f32
from .natural_cost import NaturalCostClock
from .opening_cards import tile_permits_card


class DeploymentField:
    def __init__(self,tables,opening,scene):
        self.scene=scene
        self.occupied={(u["position"]["row"],u["position"]["col"]) for u in scene.predefines}
        self.initial=opening["initial"]
        self.free_slots=self.initial["free_slots"]
        self.deploy_counts={}
        self.available_after={}
        self.dp = self.initial["cost"]
        self.cap = self.initial["cost_cap"]
        clock = opening["clock"]
        self.order = clock.get("cost_input_order", "unresolved")
        self.timer = NaturalCostClock(self.initial["cost_interval_seconds"], tables.fixed_timestep(),
                                      clock["cost_model"], clock["first_cost_frame"])

    def gain(self, frame):
        if self.dp < self.cap:
            self.dp = min(self.cap, self.dp + self.timer.advance(frame))

    def before_objects(self, frame):
        if self.order != "input_before_cost":
            self.gain(frame)

    def deployment_cost(self,uid):
        count=self.deploy_counts.get(uid,0)
        return self.initial["cards"][uid]["cost"]*(2+min(2,count))//2

    def placement_rejection(self,placement,frame,extra_occupied=(),*,allow_overlap=False):
        uid=placement["operator_id"]
        card=self.initial["cards"][uid]
        cell=placement["row"],placement["col"]
        cost=self.deployment_cost(uid)
        if frame<self.available_after.get(uid,0):
            return "redeploy_cooldown"
        if (cell in self.occupied and not allow_overlap) or cell in extra_occupied:
            return "tile_occupied"
        if cost>self.dp:
            return "insufficient_cost"
        if card["slots"]>self.free_slots:
            return "deployment_limit"
        grid=self.scene.level["mapData"]["map"]
        if not (0<=cell[0]<len(grid) and 0<=cell[1]<len(grid[0])):
            return "outside_map"
        if (uid in (self.scene.level["excludeCharIdList"] or ()) or
                {"row":cell[0],"col":cell[1]} in (self.scene.level["tilesDisallowToLocate"] or ()) or
                not tile_permits_card(card,self.scene.tile(*cell))):
            return "illegal_tile"
        return None

    def place_operator(self,placement,extra_occupied=(),*,allow_overlap=False):
        reason = self.placement_rejection(placement, placement["frame"], extra_occupied, allow_overlap=allow_overlap)
        if reason:
            return reason
        uid = placement["operator_id"]
        cell = placement["row"], placement["col"]
        self.occupied.add(cell)
        self.free_slots-=self.initial["cards"][uid]["slots"]
        self.dp-=self.deployment_cost(uid)
        self.deploy_counts[uid]=self.deploy_counts.get(uid,0)+1
        return None


class RangedReentries:
    """Apply subsequent deployments without rebuilding the stage's enemies or their effects."""
    @classmethod
    def for_request(cls,tables,stage,world,request,first):
        if any(a["operator_id"]==world.operator and a.get("kind","deploy")=="deploy" and a["frame"]>first for a in request["actions"]):
            return cls(tables,stage,world,request,first)
        return None

    def __init__(self,tables,stage,world,request,first):
        self.world=world
        self.uid=world.operator
        self.manual_operators={self.uid}
        self.first=first
        self.orders=defaultdict(list)
        self.paid={}
        self.placed={}
        self.field=DeploymentField(tables,stage,world.scene)
        self.step=int(tables.fixed_timestep()*ONE)
        self.cooldowns = {uid: redeploy_frames(_raw_f32(card["panel_attributes"]["respawnTime"]), self.step)
                          for uid, card in world.cards.items()}
        for a in request["actions"]:
            self.orders[a["frame"]].append(a)
        self.last=-1

    def observe_deployments(self, frame, trace, overlap_at):
        for key, action in trace.deployments.items():
            uid = key[0]
            if uid in self.field.initial["cards"]:
                overlap = overlap_at(action) if overlap_at else None
                available = uid not in self.placed and self.field.placement_rejection(
                    action, frame, allow_overlap=overlap is not None) is None
                trace.observe(key, frame, available)

    def advance(self,frame,log,*,overlap_at=None,replace=None,record_inputs=False):
        deployed=None
        field=self.field
        trace = stage_readiness.get()
        while self.last<frame:
            self.last+=1
            f=self.last
            field.before_objects(f)
            if trace is not None:
                self.observe_deployments(f, trace, overlap_at)
            for order, a in enumerate(self.orders.get(f,())):
                if trace is not None:
                    trace.cost_bars[f, a["operator_id"], a.get("kind", "deploy")] = field.timer.bar(field.dp, field.cap)
                if order and trace is not None:
                    self.observe_deployments(f, trace, overlap_at)
                uid=a["operator_id"]
                if a.get("kind","deploy")=="withdraw" and uid not in self.manual_operators:
                    if uid in self.placed:
                        self.leave(f,uid,manual=True)
                        if record_inputs:
                            log.append(dict(kind="withdraw",frame=f,operator_id=uid))
                    elif record_inputs:
                        log.append(dict(kind="withdraw_rejected",frame=f,operator_id=uid,reason="not_deployed"))
                if a.get("kind","deploy")!="deploy":
                    continue
                if trace is not None:
                    trace.record(f, uid, "deploy", (uid, a["row"], a["col"]), "deployable_since")
                price=field.deployment_cost(uid)
                overlap = overlap_at(a) if overlap_at else None
                reason="already_deployed" if uid in self.placed else field.place_operator(a,allow_overlap=overlap is not None)
                if reason:
                    if record_inputs or f>self.first and uid==self.uid:
                        log.append(dict(kind="deploy_rejected",frame=f,reason=reason,operator_id=uid))
                    continue
                if overlap is not None:
                    replace(f, overlap, uid)
                self.placed[uid],self.paid[uid]=a,price
                if record_inputs and uid not in self.manual_operators:
                    log.append(dict(kind="ally_deployed",frame=f,operator_id=uid,row=a["row"],col=a["col"]))
                if uid==self.uid and f>self.first:
                    w=self.world
                    w.hp=_raw_f32(w.cards[uid]["panel_attributes"]["maxHp"])
                    w.present,w.deployment_frame=True,f
                    if w.incoming:
                        w.incoming.units[uid]=dict(w.unit_templates[uid],placement=dict(a),hp=w.hp)
                        w.incoming.move_holder(uid,a["row"],a["col"])
                    tile=w.tiles[a["row"],a["col"]]
                    deployed=dict(a,tile_z=tile["position"]["z"]-tile["locate_height_offset"])
            if field.order=="input_before_cost":
                field.gain(f)
        return deployed

    def leave(self,frame,uid,*,manual):
        if uid not in self.placed:
            return
        field=self.field
        row=self.placed.pop(uid)
        field.occupied.discard((row["row"],row["col"]))
        card=field.initial["cards"][uid]
        field.free_slots+=card["slots"]
        field.available_after[uid]=frame+self.cooldowns[uid]
        if manual:
            field.dp=min(field.cap,field.dp+min(card["cost"],self.paid[uid]//2))
