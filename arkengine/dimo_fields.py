"""V079 活字拓印、书刀、饷事和操戈。地块与所有队列均属本局。"""
from collections import defaultdict
from copy import deepcopy
from math import hypot

from . import dimo_carp
from .arclight_fields import bb, cell
from .deployment import redeploy_frames
from .dimo_scene import FISH, KNIFE, MOUNTAIN, RIDGE, SOLDIER, SUPPLY, WORDS
from .fixed import ONE
from .mystic_timing import fixed_wait_frames
from .volley_damage import _raw_f32


def neighbors(pos):
    r, c = pos
    return ((r-1,c), (r,c-1), (r,c+1), (r+1,c))


class Printing:
    try_dive = dimo_carp.try_dive
    move_carp = dimo_carp.move_carp

    def __init__(self, battle):
        self.b = battle
        self.env = env = battle.scene.recal.env
        self.words = {}
        exits = []
        for r in range(battle.rows):
            for c in range(battle.cols):
                tile = battle.scene.tile(r, c)
                if tile["tileKey"] == "tile_character":
                    self.words[r, c] = bb(tile["blackboard"])["zi_tile_type"]
                elif tile["tileKey"] == "tile_end":
                    exits.append((r, c))
        self.exits = exits
        self.ridges = {}
        self.devices = {}
        self.routes = {}
        self.carp = {}
        self.queue = defaultdict(list)
        self.round = 0
        self.next_print = self.frames(env["print_sp"] - env["print_initial_sp"])
        # V079 在触发当帧开始更新进度，完成后重置技力，下一帧才可充能。
        self.duration = self.frames(2)
        self.period = self.frames(env["print_sp"]) + self.duration - 1
        self.blocked = set()
        # Act49SidePrintingManager._printFuncDelay / _enemyCampTileSummonInterval
        self.effect_delay = self.frames(.3)
        self.interval = self.frames(.3)
        self.late = None
        level = battle.scene.level
        branch, = level["branches"]["cai_fish"]["phases"][0]["actions"]
        if branch["key"] != FISH or branch["count"] != 1 or branch["preDelay"]:
            raise ValueError("涤墨饷事分支发生变化")
        self.fish_route = len(level["routes"])
        level["routes"].append(deepcopy(level["extraRoutes"][branch["routeIndex"]]))

    def frames(self, seconds):
        return fixed_wait_frames(seconds / self.b.dt)

    def change(self, pos, word, source):
        old = self.words[pos]
        self.words[pos] = word
        self.b.log("word_change", cell=pos, before=old, after=word, source=source)

    def _route(self, pos):
        b = self.b
        goal = min(self.exits, key=lambda g: b.navigation.get_map(g)[0].get(pos, float("inf")))
        if pos not in b.navigation.get_map(goal)[0]:
            raise ValueError(f"找不到字格 {pos} 至蓝门的地面路线")
        if (pos, goal) not in self.routes:
            routes = b.scene.level["routes"]
            self.routes[pos, goal] = len(routes)
            routes.append(dict(routes[0], startPosition=dict(row=pos[0], col=pos[1]),
                               endPosition=dict(row=goal[0], col=goal[1]), checkpoints=[]))
        return self.routes[pos, goal]

    def _ridge(self, pos, active):
        b = self.b
        tile = b.scene.tile(*pos)
        if active:
            if pos in self.ridges:
                return
            self.ridges[pos] = tile.copy(), b.tiles[pos]
            tile.update(heightType="HIGHLAND", buildableType="RANGED", passableMask="FLY_ONLY")
            b.tiles[pos] = dict(b.tiles[pos], position=dict(b.tiles[pos]["position"],
                                z=b.tiles[5,3]["position"]["z"]))
            b.navigation.cost.pop(pos, None)
        elif pos in self.ridges:
            for a in tuple(b.operators.values()):
                if a.alive and (a.row, a.col) == pos:
                    b.leave(a, "ridge_removed")
            old, b.tiles[pos] = self.ridges.pop(pos)
            tile.update(old)
            b.navigation.cost[pos] = 1
        else:
            return
        b.navigation.maps.clear()
        b.log("ridge_change", operator_id=RIDGE, cell=pos, active=active)

    def deploy_device(self, action):
        b = self.b
        uid = action["operator_id"]
        pos = action["row"], action["col"]
        _, token, cost, _, reason = b.deployment_terms(action)
        if reason:
            b.log("deploy_rejected", operator_id=uid, reason=reason, dp=b.dp, cost=cost)
            return
        b.dp -= cost
        b.inventory[uid] -= 1
        b.paid_count[uid] += 1
        until = b.frame + self.frames(1 if uid == KNIFE else .5)
        self.devices[pos] = (uid, until)
        b.log("deploy", operator_id=uid, instance_id=f"{uid}#{b.paid_count[uid]}", row=pos[0], col=pos[1],
              direction=action.get("direction", "UP"), paid=cost, dp=b.dp, expires=until)
        if uid != KNIFE:
            word, = (key for key, card in WORDS.items() if card == uid)
            self.change(pos, word, uid)
        b.charge_extra_cost(uid)

    def _device_end(self, pos, uid):
        b = self.b
        del self.devices[pos]
        if uid != KNIFE:
            b.inventory[KNIFE] = 1
            b.log("word_placed", operator_id=uid, cell=pos, knife_ready=b.ready_at[KNIFE])
            return
        cd = b.scene.recal.token_cards[uid]["panel"]["respawnTime"]
        b.ready_at[uid] = b.frame + redeploy_frames(_raw_f32(cd), _raw_f32(b.dt))
        if b.scene.recal.force_withdraw:
            for actor in tuple(b.operators.values()):
                if actor.alive and actor.uid in b.cards and (actor.row, actor.col) in neighbors(pos):
                    b.leave(actor, "knife_forced_withdraw")
        self._ridge(pos, False)
        word = self.words[pos]
        if word in WORDS:
            b.inventory[WORDS[word]] += 1
            self.change(pos, "Empty", uid)
        else:
            b.inventory[KNIFE] = 1
            if word == "Carp" and not self.env.get("forbid_carp_being_erased"):
                e = self.carp.pop(pos)
                self.change(pos, "Empty", uid)
                e.hp = 0
                b.finish_enemy(e)
        b.log("knife_end", operator_id=uid, cell=pos, word=word, knife_ready=b.ready_at[uid])

    def _damage(self):
        b = self.b
        self.round += 1
        self.late = b.frame + self.effect_delay
        self.next_print += self.period
        b.log("print_damage", index=self.round, effect_frame=self.late,
              reset_frame=b.frame+self.duration-1, next_frame=self.next_print)
        for a in tuple(b.operators.values()):
            pos = a.row, a.col
            if not a.alive or pos not in self.words or pos in self.ridges:
                continue
            if a.deployment_protection and a.deployment_protection.active_at(b.frame):
                continue
            loss = _raw_f32(self.env["print_dmg_to_ally"])
            if hasattr(a.handler, "receive_packet"):
                a.hp = a.handler.receive_packet(None, loss, "true")
            else:
                a.hp = max(0, a.hp - loss)
            b.log("print_ally_hit", operator_id=a.uid, target=a.key, cell=pos, damage=loss/ONE, hp_after=a.hp/ONE)
            if a.alive and a.hp <= 0:
                b.leave(a, "operator_defeated")
            elif a.alive and b.scene.recal.char_stun and a.uid in b.cards:
                a.stun_until = b.frame + self.frames(b.scene.recal.char_stun)
                b.log("print_stun", operator_id=a.uid, until=a.stun_until)
        for e in (*b.live.values(), *b.supplies.values()):
            pos = cell(e.row, e.col)
            if not e.alive or e.cursor.hidden or e.hp_locked or pos not in self.words or pos in self.ridges:
                continue
            loss = _raw_f32(self.env["print_dmg_to_enemy"] * e.board.get("1.damage_scale", 1))
            before = e.hp
            e.hp = max(0, before - loss)
            b.log("print_enemy_hit", target=e.id, cell=pos, hp_after=e.hp/ONE, damage=loss/ONE,
                  **b.damage_receipt(before, e.hp))
            if not e.hp:
                if e.objective:
                    b.finish_enemy(e)
                else:
                    self._remove_supply(e, "print")
        # _PrepareForPrinting 先伤害再调用 _UpdatePrintStates，延时执行时沿用该状态。
        self.blocked = self._blocked()

    def _blocked(self):
        b = self.b
        valid = set(self.words) - self.ridges.keys()
        occupied = {(a.row, a.col) for a in b.operators.values() if a.alive}
        occupied.update(cell(e.row, e.col) for e in b.live.values() if e.key == MOUNTAIN and not e.cursor.hidden)
        blocked = valid & occupied
        todo = list(blocked)
        while todo:
            for near in neighbors(todo.pop()):
                if near in valid and near not in blocked:
                    blocked.add(near)
                    todo.append(near)
        return blocked

    def _print(self):
        b = self.b
        self.late = None
        blocked = self.blocked
        # 入队后的下一帧开始走召唤计时器，第一只也要等满一个间隔。
        due = b.frame + self.interval
        b.log("print_effect", index=self.round, blocked=sorted(blocked),
              words=[(p, k) for p, k in self.words.items() if k != "Empty"])
        for pos, word in self.words.items():
            if pos in self.ridges or pos in blocked:
                continue
            if word == "Fortune":
                b.spawn_extra(SUPPLY, self._route(pos), "fortune")
            elif word == "Highland":
                self._ridge(pos, True)
            elif word == "Camp":
                for _ in range(int(self.env["camp_tile_summon_cnt"])):
                    self.queue[due].append(pos)
                    due += self.interval
            elif word == "Carp":
                dimo_carp.surface(self, self.carp[pos], True)
            elif word not in ("Empty", "Pure"):
                b.gap("未知字格效果", word)

    def _remove_supply(self, e, reason):
        b = self.b
        e.alive = False
        del b.supplies[e.id]
        b.log("supply_end", target=e.id, reason=reason, cell=cell(e.row, e.col))

    def _advance_supply(self, e):
        b = self.b
        if b.frame < e.attack_ready_from:
            return
        _, arrived = e.cursor.step(b.frame, e.id, e.cursor.normal, sample=False)
        if b.scene.tile(*cell(e.row, e.col))["tileKey"] == "tile_hole":
            self._remove_supply(e, "hole")
        elif arrived:
            self._remove_supply(e, "reached_exit")
            before = b.dp
            b.dp = min(b.cap, b.dp + int(e.board["1.cost"]))
            b.log("supply_cost", target=e.id, gained=b.dp-before, dp=b.dp)
            if "crisisv2_05_trigger_branch_on_reach_exit" in e.buffs:
                b.spawn_extra(FISH, self.fish_route, "cai_fish")

    def pending_enemies(self):
        return bool(self.queue or self.late is not None)

    def tick(self):
        b = self.b
        if self.devices:
            for pos, (uid, until) in tuple(self.devices.items()):
                if b.frame == until:
                    self._device_end(pos, uid)
        if b.frame == self.next_print and b.finish_frame is None:
            self._damage()
        if b.frame == self.late:
            self._print()
        for pos in self.queue.pop(b.frame, ()):
            b.spawn_extra(self.env["camp_tile_summon_enemy_id"], self._route(pos), "camp")
        for e in tuple(b.supplies.values()):
            self._advance_supply(e)

    def physics(self):
        b = self.b
        for soldier in tuple(b.live.values()):
            if soldier.key != SOLDIER or b.frame < soldier.attack_ready_from:
                continue
            board = soldier.board
            for e in b.live.values():
                if (e.key == SOLDIER or e.airborne or e.cursor.hidden or e.hp_locked or e.level == "BOSS"
                        or e.soldiers >= board["1.max_stack_cnt"]):
                    continue
                if hypot(e.row-soldier.row, e.col-soldier.col) > board["1.range_radius"] + e.radius:
                    continue
                if not e.soldiers:
                    e.bonus = {k: soldier.attr(k) * board["1." + field + "_scale"]
                               for k, field in (("atk","atk"), ("def","def"), ("magicResistance","magic_resistance"))}
                e.soldiers += 1
                e.res = e.attr("magicResistance")
                b.log("soldier_absorbed", source=soldier.id, target=e.id, stacks=e.soldiers,
                      atk=e.attr("atk"), defense=e.attr("def"), resistance=e.res)
                soldier.hp = 0
                b.finish_enemy(soldier)
                break

    def damage_multiplier(self, actor, enemy, kind):
        return self.b.scene.recal.received.get(kind, 1)

    @staticmethod
    def movement_multiplier(enemy):
        return 1 + enemy.skills["erase"]["move_speed"] if enemy.stolen else 1

    @staticmethod
    def attack_speed_multiplier(actor):
        return 1

    def disarmed(self, enemy):
        return (enemy.hp_locked or enemy.casting is not None or self.b.frame < enemy.sleep_until)

    @staticmethod
    def reflected_attack(target, kind):
        return 0
