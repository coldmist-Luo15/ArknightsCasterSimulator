"""Verify specific H5-1 handoffs against the corresponding whole-battle traces."""
from concurrent.futures import ProcessPoolExecutor
import json
from math import floor
import sys

from observed_timeline import (
    B, E, L, M, T, W, SOUTH_GUN, WING, ENDING_MAGES, ROUTE, RecalBattle, cast, here, load,
    out, price, put, ready, run_caster_stage, same_inputs, tables, valid_win, warm,
)
from arkengine.attack_range import circle_in_range
from study import plan
from tools.run_caster_seeds import trial_seeds


FIRST_GUN = "w0-f0-a9-n0"


def verify(job):
    war, terrain, name = job
    moves = name.split("+")
    q = load(ROUTE)
    q.update(battle_random_seed=war, map_random_seed=terrain)
    if "spread" in moves:
        # F7 down still sees C6–E9, while putting D9 and E9 in different roles.
        q = plan(q, drop=[6426, 7020], add=[put(6426, B, "D9", "l"), put(7020, T, "F7", "d")])
    if "charge" in moves:
        # The original second S3 finishes charging at F9550. Budget two extra seconds before the F9433 mark.
        q = plan(q, drop=[7480], add=[cast(7345, T)])
    b = RecalBattle(tables, q)
    replaced = []
    if "guard" in moves:
        replaced.append((T, 9550))
    if any(move in moves for move in ("hold", "separate", "reserve")):
        replaced.extend(((M, 9576), (L, 9576)))
    if any(move in moves for move in ("separate", "lock", "arm", "relay", "relayshort", "reserve")):
        replaced.append((L, 9876))
    if "first" in moves:
        replaced.extend(((B, 3054), (B, 6426)))
    if "bait" in moves:
        replaced.append((E, 2953))
    if "fire" in moves:
        replaced.append((E, 8708))
    for operator, frame in replaced:
        b.actions[frame] = [a for a in b.actions[frame] if a["operator_id"] != operator]

    seen = 0
    killed = set()
    done = set()
    decisions = []
    old_tick = b.hostile.coroutines
    marks = []

    def press(action, reason):
        b.actions[action["frame"]].append(action)
        decisions.append(dict(reason=reason, action=action))

    def active(enemies):
        return [b.live[key] for key in enemies if key in b.live and not b.live[key].cursor.hidden]

    def can_deploy(operator, f, row, col):
        return operator not in b.operators and b.ready_at[operator] <= f and b.dp >= price(b, operator) and (row, col) not in b.occupied()

    def observe():
        nonlocal seen
        old_tick()
        if b.life <= 0:
            return
        f = b.frame
        for event in b.events[seen:]:
            if event['kind'] == 'enemy_killed':
                killed.add(event['target'])
            elif event['kind'] == 'artillery_mark':
                marks.append(event)
        seen = len(b.events)
        manta = b.operators.get(T)
        mostima = b.operators.get(M)
        logos = b.operators.get(L)

        if "first" in moves and f >= 3054 and "first_withdraw" not in done and FIRST_GUN in killed:
            done.add("first_withdraw")
            if B in b.operators:
                press(out(f, B), "首架炮机已击破")
        if "first" in moves and f >= 6426 and "first_return" not in done and can_deploy(B, f, 5, 6):
            done.add("first_return")
            press(put(f, B, "F7", "l"), "F7 有空位，玛露西尔再部署就绪且费用足够")
        if "bait" in moves and f >= 2935 and E in b.operators and "bait_withdraw" not in done:
            decoy_marked = any(e["source"] == FIRST_GUN and e["target"] == E and e["impact_frame"] > f + 3 for e in marks)
            if decoy_marked or FIRST_GUN in killed or f == 3220:
                done.add("bait_withdraw")
                press(out(f, E), "首炮红圈落在 D9" if decoy_marked else "首炮击破或仍未形成有效引炮")
        if "fire" in moves and 8600 <= f <= 8990 and "fire" not in done and E in b.operators and ready(b.operators[E], f):
            eyja = b.operators[E]
            if any(e.id in WING for e in b.targets(eyja, eyja.handler.skill_cells)):
                done.add("fire")
                press(cast(f, E), "南路末两架 A1 有一架进入火山范围")
        if "reserve" in moves and f >= 9576:
            wolf = b.operators.get(W)
            if f >= 10300 and wolf and ready(wolf, f) and "wolves" not in done and active(ENDING_MAGES | {"w0-f12-a1-n0"}):
                done.add("wolves")
                press(cast(f, W), "留莫斯提马给拉普兰德回技，末段还有漏怪风险")
            if mostima is None and "reserve_logos" not in done and can_deploy(L, f, 4, 8):
                done.add("reserve_logos")
                press(put(f, L, "E9", "u"), "失去莫斯提马后补上逻各斯")
            if logos and "lock_cast" not in done and f >= logos.deployed_frame + 300 and ready(logos, f):
                done.add("lock_cast")
                press(cast(f, L), "逻各斯二技能就绪")

        if "guard" in moves and 9360 <= f <= 9700 and "guard" not in done and manta and ready(manta, f):
            south = b.live.get(SOUTH_GUN)
            wings = b.targets(manta, manta.handler.wide)
            low = any(e.id in WING and e.col >= 5.6 for e in wings)
            # The gun starts targeting D9 around the sixth column; S3 needs 14 frames to apply its first stacks.
            before_mark = south is not None and not south.cursor.hidden and south.col >= 6.02 and low
            if before_mark or f >= 9550:
                done.add("guard")
                press(cast(f, T), "南路炮机接近第七列左沿，两架 A1 接近 D9" if before_mark else "D9 保留原开技时机")

        if ("hold" in moves or "separate" in moves) and f >= 9576 and "transfer" not in done:
            pair_down = WING <= killed
            covered = W in b.operators and manta and manta.handler.active and all(
                e in b.targets(manta, manta.handler.wide) for e in active(WING)
            )
            danger = any(e["target"] in (T, M) and e["impact_frame"] >= f for e in marks)
            separate = "separate" in moves and (danger or not manta or not covered and not pair_down)
            if separate and can_deploy(L, f, 5, 6):
                done.add("transfer")
                press(put(f, L, "F7", "r"), "南路火力未接稳，将逻各斯放 F7 留莫斯提马在 E9")
            elif not separate and (covered or pair_down or not mostima) and b.ready_at[L] <= f:
                refund = min(int(b.cards[M]["panel_attributes"]["cost"]), mostima.paid // 2) if mostima else 0
                if b.dp + refund >= price(b, L):
                    done.add("transfer")
                    if mostima:
                        reason = "两架 A1 已击破" if pair_down else "真言三技能正覆盖 A1，荒芜拉普兰德仍在场"
                        press(out(f, M), reason)
                    press(put(f, L, "E9", "u"), "交接后在 E9 朝上部署逻各斯")
        if "hold" in moves and "separate" not in moves and "lock" not in moves and f >= 9950 and logos and "lock_cast" not in done and ready(logos, f):
            done.add("lock_cast")
            press(cast(f, L), "逻各斯就绪并准备接末段地面敌人")
        if ("separate" in moves or "lock" in moves) and f >= 9800 and logos and "lock_cast" not in done and ready(logos, f):
            targets = [e.id for e in active(ENDING_MAGES) if circle_in_range(e.row, e.col, e.radius + .20, logos.handler.skill_cells, box_query=True)]
            if targets or f >= 10115:
                done.add("lock_cast")
                press(cast(f, L), "末波术师组长接近锁定范围" if targets else "锁定前保留操作余量")
        if "arm" in moves and f >= 9876 and logos and "lock_cast" not in done and ready(logos, f):
            ground = active(ENDING_MAGES)
            has_ground = any(circle_in_range(e.row, e.col, e.radius + .20, logos.handler.skill_cells, box_query=True) for e in ground)
            close_to_casting = any(e.col >= 5.15 for e in active({SOUTH_GUN}))
            if has_ground or close_to_casting or f >= 9950:
                done.add("lock_cast")
                press(cast(f, L), "术师将进锁定范围或南炮仍需真言麻痹协防")
        if ("relay" in moves or "relayshort" in moves) and f >= 9876 and logos and "lock_cast" not in done and ready(logos, f):
            mage = b.live.get("w0-f13-a3-n0")
            support = manta and manta.handler.active
            inside = support and mage and not mage.cursor.hidden and (floor(mage.row + .5), floor(mage.col + .5)) in manta.handler.wide
            short = "relayshort" in moves
            far = short and (mage is None or mage.cursor.hidden or mage.col < 4.28)
            if inside or not support or mage is None or far or f >= (9900 if short else 9955):
                done.add("lock_cast")
                press(cast(f, L), "末波术师组长已经进入真言范围，联动追加麻痹" if inside else "保留原有南路联动")

    b.hostile.coroutines = observe
    d = b.run()
    key_events = [e for e in d["events"] if e["frame"] >= 9300]
    down = [(e["frame"], e["operator_id"].split("_")[-1]) for e in key_events if e["kind"] == "operator_defeated"]
    first_leak = next(((e["target"], round(e["hp"])) for e in d["events"] if e["kind"] == "enemy_escaped"), None)
    winning = valid_win(d)
    request = plan(q, drop=[x["frame"] for x in q["actions"]], add=same_inputs(d))
    if name != "fixed" and (winning or "sample" not in moves):
        unrolled = run_caster_stage(tables, request)
        assert unrolled == d, "从 F0 展开输入后出现回放差异"
        path = here / f"manual-{war}-{terrain}-{name}.json"
        path.write_text(json.dumps(dict(request=request, decisions=decisions, result=d), ensure_ascii=False), encoding="utf8")
    return dict(war=war, terrain=terrain, name=name, kills=d["kills"], thru=d["through_frame"],
                win=winning, down=down, leak=first_leak, decisions=decisions,
                drop=next((e["frame"] for e in d["events"] if e["kind"] == "token_gained"), None))


if __name__ == "__main__":
    jobs = [
        (499045565, 1816409424, "guard"),
        (499045565, 1816409424, "guard+hold+lock"),
        (499045565, 1816409424, "guard+separate"),
        (1361227615, 1311128542, "lock"),
        (1361227615, 1311128542, "separate"),
        (1361227615, 1311128542, "hold+lock"),
        (477977462, 402528895, "fire"),
        (477977462, 402528895, "fire+lock"),
        (477977462, 402528895, "fire+separate"),
        (1727549616, 1664913877, "guard+hold+lock"),
        (1727549616, 1664913877, "separate"),
        (588925228, 398117685, "first"),
    ]
    if sys.argv[1:] == ["followup"]:
        jobs = [
            (499045565, 1816409424, "charge+guard"),
            (477977462, 402528895, "charge+guard+fire"),
            (1727549616, 1664913877, "charge+guard"),
            (499045565, 1816409424, "spread"),
            (1361227615, 1311128542, "spread"),
            (1727549616, 1664913877, "spread"),
            (477977462, 402528895, "fire+arm"),
        ]
    if sys.argv[1:] == ["relay"]:
        jobs = [
            (1361227615, 1311128542, "relay"),
            (477977462, 402528895, "fire+relay"),
            (1727549616, 1664913877, "relay"),
            (296761114, 1452984730, "relay"),
            (589476853, 1527080212, "relay"),
            (61129363, 1190947731, "relay"),
        ]
    if sys.argv[1:] == ["relayshort"]:
        jobs = [
            (1361227615, 1311128542, "relayshort"),
            (477977462, 402528895, "fire+relayshort"),
            (1727549616, 1664913877, "relayshort"),
            (296761114, 1452984730, "relayshort"),
            (589476853, 1527080212, "relayshort"),
            (61129363, 1190947731, "relayshort"),
            (551317787, 2086239378, "relayshort"),
            (1402784213, 999166733, "relayshort"),
        ]
    if sys.argv[1:] == ["bait"]:
        jobs = [
            (588925228, 398117685, "bait+first"),
            (1727549616, 1664913877, "bait+first"),
            (1361227615, 1311128542, "bait+first"),
        ]
    if sys.argv[1:] == ["reserve"]:
        jobs = [
            (477977462, 402528895, "fire+reserve"),
            (1361227615, 1311128542, "reserve"),
            (1727549616, 1664913877, "reserve"),
        ]
    if sys.argv[1:2] == ["sample"]:
        seed, count = map(int, sys.argv[2:])
        jobs = [(war, terrain, name) for war, terrain in trial_seeds(count, seed) for name in ("fixed", "relayshort+sample")]
    with ProcessPoolExecutor(max_workers=3, initializer=warm) as pool:
        for row in pool.map(verify, jobs):
            print(json.dumps(row, ensure_ascii=False), flush=True)
