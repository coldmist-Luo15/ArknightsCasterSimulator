"""Develop a slower-cost H5-1 route after removing the three reinforcement cannons."""
import json
import sys

from experiment_rows import run_rows
from observed_timeline import B, E, J, L, M, S, T, W, FIRST_GUN, SPONSOR, ROUTE, RecalBattle, cast, here, load, price, ready, same_inputs, tables
from study import A, out, plan, put, relay, run_caster_stage
from tools.run_caster_seeds import trial_seeds
from arkengine.caster_catalog import caster_loadout_options, pick_caster


DRONES = {f"w0-f{g}-a0-n{i}" for g in (5,6) for i in range(3)}
GG = "char_377_gdglow"
DURIN = "char_501_durin"
GLOW = {"glow-a1", "glow-east", "glow-keep", "glow-high", "wolf-high", "wolf-high-west"}
OPENERS = {"logos-first":L, "marcille-first":B, "eyja-first":E, "logos-mostima":L, "marcille-mostima":B,
           "left-e5":L,"left-f5":L,"left-e5-m":L,"west-marcille":B,
           "eye-high":E,"eye-high-south":E,"eye-high-keep":E,"aph-high":A,"aph-cross":A,
           "lock-lower":L,"lock-lower-eye":L,"lock-west-eye":L,"lock-right-eye":L,
           "lock-west-wolves":L,"lock-west-cover":L,"lock-west-pair":L,"lock-west-pair-left":L,"lock-west-decoy":L}
OPENERS.update({"lock-hold-north":L,"lock-hold-south":L})
OPENERS.update({"lock-snow-west":L,"lock-snow-center":L,"lock-snow-south":L})


def exact_win(d):
    return d["score"]==22 and d["squad_size"]==7 and d["scheduled"]==d["spawned"]==d["kills"] and d["remaining_life"]==1 and d["stop"]=="stage_victory_projected" and not d["combat_unresolved"]


def play(job):
    name,stage,seed,terrain=job
    root=load(ROUTE)
    glow = name in GLOW
    eye_high=name.startswith("eye-high")
    aph=name.startswith("aph-")
    lower=name.startswith("lock-")
    hold_lock=name.startswith("lock-hold")
    hold_snow=name.startswith("lock-snow")
    west_wolf=name in {"lock-west-wolves","lock-west-cover"}
    decoy=name=="lock-west-decoy"
    paired_eye=name in {"lock-west-pair","lock-west-pair-left","lock-west-decoy"}
    keeper = name=="glow-keep"
    wolf_first=name.startswith("wolf-")
    squad = {B:pick_caster(caster_loadout_options(tables),GG,3,branch="FUN-X")} if glow else {B:{"operator_id":A,"skill":3,"module":"Y"}} if aph else {B:{"operator_id":DURIN,"skill":None,"module":None}} if decoy else None
    q=plan(root,drop=[a["frame"] for a in root["actions"]],runes={"emppnt_level_up_2":"global_costrecovery_2"},
           squad=squad,add=[put(721,S,"F7","r"),cast(970,S)]+([] if hold_snow else [out(2900 if keeper else 2030,S)]))
    q.update(battle_random_seed=seed,map_random_seed=terrain)
    b=RecalBattle(tables,q)
    issued=[]
    flags=set()
    old=b.hostile.coroutines
    first=GG if glow else OPENERS[name]
    second=L if first==E else E
    west = name.startswith("left-") or name=="west-marcille"
    mostima_first=name.endswith("mostima") or name=="left-e5-m"
    early_lasers = {"w0-f3-a0-n0","w0-f3-a1-n0","w0-f3-a2-n0"}
    def add(key,action):
        flags.add(key)
        issued.append(action)
        b.actions[action["frame"]].append(action)

    def available(uid,row,col):
        return (uid not in b.operators and b.ready_at[uid]<=b.frame and b.dp>=price(b,uid) and (row,col) not in b.occupied())

    def tick():
        old()
        f=b.frame
        if b.life<=0 or f<(1820 if hold_snow else 2031):
            return
        e=b.live.get(FIRST_GUN)
        f7=4 if first==E else 5
        initial=(first,"D9","u",3,8) if first==E else (first,"F7","r",f7,6)
        aid=(L,"F7","r",5,6) if second==L else (E,"D9","u",3,8)
        if eye_high:
            initial=(E,"F7","r",5,6)
        if aph:
            initial=(A,"F7","l",5,6)
        if lower:
            initial=(L,"C6","u",2,5)
            aid=(E,"F7","r",5,6)
            if name.startswith("lock-west"):
                initial=(L,"E5","l",4,4)
            if name=="lock-west-pair-left":
                aid=(E,"F7","l",5,6)
            if west_wolf:
                aid=(W,"F7","l",5,6)
        if hold_lock:
            initial=(L,"F7","r",5,6)
            if name=="lock-right-eye":
                initial=(L,"C6","r",2,5)
        if hold_snow:
            initial=(L,"C6","u",2,5) if name=="lock-snow-center" else (L,"E5","l",4,4)
            aid=(E,"D9","l",3,8) if name=="lock-snow-south" else (E,"C6","r",2,5) if initial[3]!=2 else (E,"E5","r",4,4)
            snow=b.operators.get(S)
            if snow and ready(snow,f) and "snow-first-a1" not in flags:
                if any(u.id in early_lasers|{FIRST_GUN} for u in b.targets(snow,snow.handler.skill)):
                    add("snow-first-a1",cast(f,S))
        if glow and "first" not in flags:
            grow,gcol,gtile=(5,6,"F7") if name=="glow-high" else (2,5,"C6")
            if (not wolf_first or "wolf_post" in flags and f>=2720) and available(GG,grow,gcol):
                add("first",put(f,GG,gtile,"r"))
        gold=b.operators.get(GG)
        if gold and ready(gold,f):
            imminent=[e for e in b.live.values() if not e.cursor.hidden and (e.id in early_lasers|DRONES or e.id.startswith(("w0-f11", "w0-f12")))]
            if imminent:
                add("glow_"+str(f),cast(f,GG))
        if west:
            aid=(E,"F5" if name=="left-f5" else "E5","r",5 if name=="left-f5" else 4,4)
        for rule,spec in (("first",initial),("second",aid)):
            u,tile,direction,row,col=spec
            if (eye_high or aph or name=="lock-lower" or hold_lock) and rule=="second":
                break
            if not glow and rule not in flags and (rule=="first" or "first" in flags) and available(u,row,col):
                add(rule,put(f,u,tile,direction))
                if u==W:
                    flags.add("wolf_post")
                break
        primary=b.operators.get(A) if aph else None
        if primary:
            target=b.live.get("w0-f3-a0-n0")
            if target and not target.cursor.hidden and "aph-open" not in flags and ready(primary,f):
                add("aph-open",cast(f,A))
            fields=primary.handler.field.card
            if target and not target.cursor.hidden and primary.handler.mode=="magazine" and fields.ready and b.dp>=fields.cost:
                if "aph-first-relay" not in flags and target.row<4.4:
                    add("aph-first-relay",relay(f,"early_down","F6","d"))
                elif "early_down" in fields.active and "aph-aim" not in flags:
                    tile="D6" if name=="aph-cross" else "C6"
                    if target.row<=3.6:
                        add("aph-aim",relay(f,"early_west",tile,"l"))
                elif target.col>5.25 and target.row>3.25 and "aph-release" not in flags:
                    flags.add("aph-release")
                    for key in tuple(fields.active):
                        add("pull_"+key,dict(frame=f,operator_id=A,kind="relay_withdraw",relay=key))
        for u in (L,E,B):
            actor=b.operators.get(u)
            if actor is None or not ready(actor,f):
                continue
            if u==B:
                if "early_blast" not in flags:
                    add("early_blast",cast(f,B))
                    add("end_chant",cast(f+95,B))
                elif "early_blast_two" not in flags and f>=actor.deployed_frame+525 and e:
                    add("early_blast_two",cast(f,B))
                continue
            if u==E and f>=2300 and "early_volcano" not in flags:
                targets=b.targets(actor,actor.handler.skill_cells)
                matches=any(t.id in early_lasers for t in targets) if west or eye_high or lower else e in targets
                if paired_eye:
                    matches=f>=3100 and any(t.id=="w0-f3-a1-n0" for t in targets)
                if matches and (not eye_high or f>=2450):
                    add("early_volcano",cast(f,E))
            if u==L and f>=2250 and "early_lock" not in flags:
                threats=b.targets(actor,actor.handler.skill_cells)
                first_ready=2250 if name.startswith("lock-west") or hold_snow else 2520
                focus=(threats and threats[0].id=="w0-f3-a0-n0" and first_ready<=f<=3000) if lower else e in threats
                if hold_lock:
                    focus=e in threats and f>=2535
                if focus:
                    add("early_lock",cast(f,L))
            if u==L and f>=3670 and "sponsor_lock" not in flags and "early_lock" in flags:
                targets=b.targets(actor,actor.handler.skill_cells)
                if targets and targets[0].id in DRONES|{SPONSOR}:
                    add("sponsor_lock",cast(f,L))
        if west and 2740<=f<=3550 and "safeguard" not in flags and first in b.operators:
            for e_id in early_lasers:
                clock=b.hostile.states.get(e_id)
                if clock and clock.release and 0<clock.release-f<=4 and any(u.uid==first for u in clock.targets):
                    add("safeguard",out(f,first))
                    break
        if decoy and 2550<=f<3450 and "decoy" not in flags:
            cannon=b.hostile.states.get(FIRST_GUN)
            if cannon and cannon.release and 1<=cannon.release-f<=5 and any(x.uid==E for x in cannon.targets):
                p=b.operators.get(L)
                cost=price(b,DURIN)
                if b.dp<cost and p and b.dp+p.paid//2>=cost:
                    add("cash",out(f,L))
                if b.dp>=cost or "cash" in flags:
                    add("decoy",put(f,DURIN,"E9","l"))
        if hold_lock and e and 2770<=f<=3200 and "second" not in flags:
            shell=b.hostile.states.get(FIRST_GUN)
            row,col,tile=(5,10,"F11") if name=="lock-hold-north" else (3,8,"D9")
            if shell and shell.release and 1<=shell.release-f<=5 and any(a.uid==L for a in shell.targets):
                if available(E,row,col) and (e.row-row)**2+(e.col-col)**2<=2.2**2:
                    add("second",put(f,E,tile,"l"))
        for land,src,center,_,profile in b.hostile.shells:
            if 1<=land-f<=6 and "move_bait" not in flags:
                d=b.operators.get(DURIN)
                if d and center==(d.row,d.col):
                    add("leave_decoy",out(f,DURIN))
                    continue
                bait=b.operators.get(E)
                if bait and center==(bait.row,bait.col):
                    add("move_bait",out(f,E))
        if west_wolf and f>=3390 and "third" not in flags:
            site=(3,8,"D9","u") if name=="lock-west-cover" else (5,10,"F11","l")
            row,col,tile,face=site
            if available(E,row,col):
                add("third",put(f,E,tile,face))
        wland=3060 if aph else 2790 if eye_high else 2031 if wolf_first else 2570 if glow else 3180 if not mostima_first else 4340
        mland=3180 if mostima_first else 3680
        wolf_tile=(5,6,"F7","r") if wolf_first else (3,8,"D9","u") if glow and name not in {"glow-east","glow-high"} else (5,10,"F11","l")
        if eye_high or aph:
            wolf_tile=(3,8,"D9","l") if name=="eye-high-south" else (4,4,"E5","r")
        wrow,wcol,wtile,wface=wolf_tile
        mrow,mcol,mtile=(4,4,"E5") if name=="wolf-high-west" else (4,8,"E9") if glow and name!="glow-east" else (3,8,"D9")
        if f>=wland and "wolf_post" not in flags and available(W,wrow,wcol):
            add("wolf_post",put(f,W,wtile,wface))
        elif f>=mland and "mostima_post" not in flags and available(M,mrow,mcol) and (mostima_first or "wolf_post" in flags):
            add("mostima_post",put(f,M,mtile,"l"))
        wolf=b.operators.get(W)
        if wolf and ready(wolf,f) and f>=(2300 if wolf_first else 2630 if west_wolf else 2780 if glow or eye_high else 3440):
            threats={u.id for u in b.live.values() if not u.cursor.hidden}
            if threats.intersection(DRONES|early_lasers|{SPONSOR}) or f>=4100:
                add("wolves_"+str(f),cast(f,W))
        mostima=b.operators.get(M)
        if mostima and ready(mostima,f):
            targets=b.targets(mostima,mostima.handler.ranges[True])
            if any(u.id in DRONES or u.id.startswith(("w0-f9","w0-f11","w0-f12")) for u in targets):
                add("mostima_"+str(f),cast(f,M))
        if f>=4750 and "jam" not in flags and b.inventory[J]:
            for row,col,tile in ((4,4,"E5"),(5,6,"F7")):
                if available(J,row,col):
                    add("jam",put(f,J,tile,"l"))
                    break
        if f>=5520 and "snow_post" not in flags and available(S,5,4):
            add("snow_post",put(f,S,"F5","r"))
        snow=b.operators.get(S)
        if snow and ready(snow,f) and f>=5600:
            if any(u.id in DRONES or u.id.startswith(("w0-f8","w0-f9","w0-f11")) for u in b.targets(snow,snow.handler.skill)):
                add("snow_"+str(f),cast(f,S))

    b.hostile.coroutines=tick
    d=b.run()
    dead={e["target"]:e["frame"] for e in d["events"] if e["kind"]=="enemy_killed"}
    result=dict(i=name,battle=seed,map=terrain,k=d["kills"],f=d["through_frame"],win=exact_win(d),scheduled=d["scheduled"],
        cannon=dead.get(FIRST_GUN),sponsor=dead.get(SPONSOR),first=sum(k in dead for k in DRONES),
        death=[(e["frame"],e["operator_id"]) for e in d["events"] if e["kind"]=="operator_defeated"],
        rejects=[(e["frame"],e["operator_id"],e.get("reason")) for e in d["events"] if e["kind"]=="deploy_rejected"],
        leak=next(((e["target"],round(e["hp"])) for e in d["events"] if e["kind"]=="enemy_escaped"),None),
        actions=issued)
    if result["win"] or stage=="probe":
        future=[a for f,rows in b.actions.items() if f>d["through_frame"] for a in rows]
        replay=plan(q,drop=[a["frame"] for a in q["actions"]],add=same_inputs(d)+future)
        assert run_caster_stage(tables,replay)==d
        (here/f"economical-{name}-{seed}-{terrain}.json").write_text(json.dumps(dict(request=replay,result=d,record=result)),encoding="utf8")
    return result


if __name__=="__main__":
    tag=sys.argv[1]
    pairs=[(628155088,196929602),(1257960646,842931806)]
    run_rows(here/f"economical-{tag}.jsonl",play,[(n,"probe",a,b) for a,b in pairs for n in sys.argv[2:]],4)
