"""Bend the opening magazine back toward the first lasers while retaining the early cannon clear."""
import json
import sys

from aphris_turning_opening import opening
from experiment_rows import run_rows
from observed_timeline import (
    B, E, J, L, M, S, T, W, ROUTE, SPONSOR, RecalBattle, cast, here, load, price, ready, run_caster_stage,
    same_inputs, tables, valid_win,
)
from study import A, out, plan, put, relay
from tools.run_caster_seeds import trial_seeds


LASERS = {"w0-f5-a0-n0", "w0-f5-a0-n1", "w0-f5-a0-n2", "w0-f6-a0-n0", "w0-f6-a0-n1", "w0-f6-a0-n2"}


def play(job, ending=None, label=None):
    name, mode, seed, terrain = job
    q=load(ROUTE)
    q.update(battle_random_seed=seed,map_random_seed=terrain)
    first_skill = {"early-line":2240, "early-line-late":2310}.get(name,2365)
    ground = name in ("ground-d6","ground-e6")
    support_north = name in ("magazine-north-mantra","magazine-north-guard")
    north_redirect=name in ("magazine-north-bend","magazine-north-bend-early") or support_north
    north_fire = name in ("magazine-north","magazine-north-late","magazine-north-mute") or north_redirect
    late_coverage=name in ("magazine-fire-east","magazine-fire-center")
    bend = name in ("magazine-bend","magazine-bend-preempt") or north_fire or late_coverage
    clean_magazine = name in ("magazine","magazine-preempt","magazine-split") or bend
    south_mostima = name in ("south-mostima","south-mostima-press","south-first") or clean_magazine
    if name!="fixed":
        q=opening(q,(3,first_skill,0,2670,3054,2219,"F5","r"))
        q=plan(q,squad={B:{"operator_id":A,"skill":3,"module":"Y"}})
    if name in ("early-line", "early-line-late"):
        deploy=1470 if name=="early-line" else 1540
        q=plan(q,drop=[1662,1670],add=[out(deploy-2,S),put(deploy,A,"F5","r")])
    if ground:
        q=plan(q,drop=[5415,5448,5736],runes={"token_build_b":"token_build_a"})
    if south_mostima:
        old_land=next(a["frame"] for a in q["actions"] if a["operator_id"]==A and a["frame"]>=6300 and a.get("kind") is None)
        mostima_land=3154 if name=="south-first" else 3296
        aphris_site = "C6" if name=="magazine-split" else "E9"
        q=plan(q,drop=[3296,old_land,7020],add=[put(mostima_land,M,"D9","l"),put(old_land,A,aphris_site,"r" if aphris_site=="C6" else "l"),
                                               put(7020,T,"F7","l" if support_north else "d")]+([out(9510,A)] if aphris_site=="E9" else []))
    if clean_magazine:
        q["actions"]=[a for a in q["actions"] if a["operator_id"]!=A or a["frame"]<6300 or a.get("kind")!="skill"]
        if name=="magazine-split":
            q["actions"]=[a for a in q["actions"] if a["operator_id"]!=E or a["frame"]<8473]
            q=plan(q,add=[put(8473,E,"E9","l"),out(9510,E)])
    if north_fire:
        q["actions"]=[a for a in q["actions"] if not (a["operator_id"]==E and a["frame"]>=8300 or a["operator_id"]==S and a["frame"]>=8300)]
        handoff=7050 if name=="magazine-north" else 7350
        runes={"enemy_silenceImmue_a":"enemy_silenceImmue_b"} if name=="magazine-north-mute" else None
        q=plan(q,add=[out(handoff,S),put(handoff+1,E,"F5","r")],runes=runes)
    if late_coverage:
        q["actions"]=[a for a in q["actions"] if a["operator_id"]!=E or a["frame"]<8300]
    wolf_forward = name in ("wolf-left", "wolf-down")
    delay_pack = name in ("pack-overlap", "pack-late")
    keeps_host = name in ("elbow", "follow") or wolf_forward
    if keeps_host:
        q["actions"]=[a for a in q["actions"] if a["operator_id"]!=A or a["frame"]<3054]
    if wolf_forward:
        q["actions"]=[a for a in q["actions"] if a["operator_id"]!=W or a["frame"]<3700]
        q=plan(q,drop=[3152],add=[put(3152,W,"E5","l" if name=="wolf-left" else "d"),out(4660,W)])
    if delay_pack:
        q["actions"]=[a for a in q["actions"] if a["operator_id"]!=W or a.get("kind")!="skill"]
    if ending:
        q=ending.prepare(q)
    b=RecalBattle(tables,q)
    base=b.hostile.coroutines
    actions=[]
    flags=set()
    def issue(label,action):
        flags.add(label)
        actions.append(action)
        b.actions[action["frame"]].append(action)

    def see():
        base()
        f=b.frame
        if b.life <=0:
            return
        if ending:
            ending.act(b,issue,flags)
        if clean_magazine and f>=7492:
            operator=b.operators.get(A)
            if operator and "magazine_open" not in flags and ready(operator,f):
                issue("magazine_open",cast(f,A))
            middle=b.live.get("w0-f9-a1-n0")
            if bend and operator and operator.handler.mode=="magazine" and 7500<=f<=9320:
                card=operator.handler.field.card
                if middle and middle.row<1.5 and "shift" not in flags and card.ready and b.dp>=card.cost:
                    if "down_b" not in flags:
                        issue("down_b",relay(f,"down_b","E8","d"))
                    elif "west_b" not in flags and "down_b" in card.active:
                        issue("west_b",relay(f,"west_b","B8","l"))
                if f>=7780 and (not middle or middle.row>=1.5) and "shift" not in flags:
                    for token in ("down_b","west_b"):
                        if token in card.active:
                            issue("remove_"+token,dict(frame=f,operator_id=A,kind="relay_withdraw",relay=token))
                    flags.add("shift")
                if "shift" in flags and card.ready and b.dp>=card.cost and not (north_redirect and not middle):
                    if "down_c" not in flags:
                        issue("down_c",relay(f,"down_c","E7","d"))
                    elif "cross_c" not in flags and "down_c" in card.active:
                        facing="r" if middle and middle.col>6.35 else "l"
                        issue("cross_c",relay(f,"cross_c","C7",facing))
                if "cross_c" in card.active and card.active["cross_c"]["direction"]=="LEFT" and middle and middle.col>6.55 and "open_right" not in flags:
                    issue("open_right",dict(frame=f,operator_id=A,kind="relay_withdraw",relay="cross_c"))
                if north_redirect and not middle and f>=(8380 if name=="magazine-north-bend-early" else 8500):
                    laser=b.live.get("w0-f11-a4-n0") or b.live.get("w0-f11-a5-n0")
                    if laser and not laser.cursor.hidden and 2.45<=laser.col<=7.3:
                        if laser.row>=3.5 and laser.row<4.5 and "straight_north" not in flags:
                            for token in ("down_c","cross_c","left_d"):
                                if token in card.active:
                                    issue("removed_"+token,dict(frame=f,operator_id=A,kind="relay_withdraw",relay=token))
                            flags.add("straight_north")
                        elif 2.5<=laser.row<3.5 and "north_d" not in flags and "down_c" in card.active and card.ready and b.dp>=card.cost:
                            issue("north_d",relay(f,"left_d","D7","l"))
            eager = name=="magazine-preempt" or name in ("magazine-bend-preempt","magazine-north-guard") and middle and middle.hp>24000*2**32
            if eager and 7870<=f<8656 and "preempt" not in flags:
                mostima=b.operators.get(M)
                if mostima and ready(mostima,f) and any(e.id=="w0-f9-a1-n0" for e in b.targets(mostima,mostima.handler.ranges[True])):
                    b.actions[8656]=[a for a in b.actions[8656] if a["operator_id"]!=M]
                    issue("preempt",cast(f,M))
            if name=="magazine-split" and 8708<=f<=9290 and "eyjafjalla" not in flags:
                eye=b.operators.get(E)
                if eye and ready(eye,f) and any(e.id.startswith("w0-f11-") for e in b.targets(eye,eye.handler.skill_cells)):
                    issue("eyjafjalla",cast(f,E))
            if north_fire and (8240 if name=="magazine-north-mute" else 7950)<=f<=8890 and "eyjafjalla" not in flags:
                eye=b.operators.get(E)
                if eye and ready(eye,f):
                    opponents=b.targets(eye,eye.handler.skill_cells)
                    north=sum(e.id.startswith("w0-f11-") and e.row>=3.5 for e in opponents)
                    if north>=2 or north and f>=8380:
                        issue("eyjafjalla",cast(f,E))
            if late_coverage:
                east = name=="magazine-fire-east"
                occupant=W if east else T
                mid_laser=b.live.get("w0-f9-a6-n0")
                cover= east or not middle and (not mid_laser or mid_laser.hp<=1500*2**32)
                if cover and (7900 if east else 8200)<=f<=8650 and "moved_eyja" not in flags and E not in b.operators:
                    if b.ready_at[E]<=f and b.dp>=price(b,E):
                        if occupant in b.operators:
                            issue("left_eyja_platform",out(f,occupant))
                        issue("moved_eyja",put(f,E,"F11" if east else "F7","l"))
                eye=b.operators.get(E)
                if 8500<=f<=10000 and eye and "eyjafjalla" not in flags and ready(eye,f):
                    needles=[e for e in b.targets(eye,eye.handler.skill_cells) if e.id.startswith("w0-f11-") and e.row>=3.5 and e.id.split("-")[-2] in ("a0","a1","a2","a3","a4","a5")]
                    if len(needles)>=2 or needles and f>=9300:
                        issue("eyjafjalla",cast(f,E))
        if name in ("south-mostima-press","south-first") and 4570<=f<4900 and "first_mostima" not in flags:
            caster=b.operators.get(M)
            if caster and ready(caster,f):
                if any(e.id in LASERS for e in b.targets(caster,caster.handler.ranges[True])):
                    b.actions[4900]=[a for a in b.actions[4900] if a["operator_id"]!=M]
                    issue("first_mostima",cast(f,M))
        if ground:
            row=3 if name=="ground-d6" else 4
            if 4860<=f<5350 and "device" not in flags and b.inventory[J] and b.dp>=40 and (row,5) not in b.occupied():
                issue("device",put(f,J,"D6" if row==3 else "E6","l"))
            if 5448<=f<=6500 and "snow" not in flags and S not in b.operators and (5,4) not in b.occupied():
                if b.ready_at[S]<=f and b.dp>=price(b,S):
                    issue("snow",put(f,S,"F5","r"))
            snow=b.operators.get(S)
            if f>=5736 and f<=6620 and snow and "snowfire" not in flags and ready(snow,f):
                if any(e.id in LASERS or e.id.startswith("w0-f8-") for e in b.targets(snow,snow.handler.skill)):
                    issue("snowfire",cast(f,S))
            if f>=5950 and "leave_device" not in flags and "device" in flags and LASERS.isdisjoint(b.live):
                device=next((a for a in b.operators.values() if a.uid==J),None)
                if device:
                    command=out(f,J)
                    command["instance_id"]=device.key
                    issue("leave_device",command)
            if f>=6426 and "adjust_aphris" not in flags:
                if f==6426:
                    b.actions[6426]=[a for a in b.actions[6426] if a["operator_id"]!=A]
                if A not in b.operators and b.ready_at[A]<=f and b.dp>=price(b,A) and (5,6) not in b.occupied():
                    issue("adjust_aphris",put(f,A,"F7","l"))
        if delay_pack and f>=3404:
            wolf=b.operators.get(W)
            if wolf and ready(wolf,f):
                first_leaks=[e for e in b.live.values() if e.id.startswith("w0-f3-") and not e.cursor.hidden
                             and e.hp>3500*2**32]
                planned=3570 if name=="pack-overlap" else 3685
                if "pack1" not in flags and (first_leaks or f>=planned):
                    issue("pack1",cast(f,W))
                if "pack1" in flags and "pack2" not in flags and f>=6430 and any(k in b.live for k in ("w0-f8-a0-n0","w0-f9-a7-n0","w0-f10-a1-n0")):
                    issue("pack2",cast(f,W))
                if "pack2" in flags and "pack3" not in flags and f>=9010 and any(k in b.live for k in ("w0-f11-a6-n0","w0-f11-a9-n0","w0-f11-a10-n0")):
                    issue("pack3",cast(f,W))
        if f<3900:
            return
        actor=b.operators.get(A)
        if wolf_forward and f>=8180 and "wolves_return" not in flags and W not in b.operators:
            if b.ready_at[W]<=f and b.dp>=price(b,W) and (5,10) not in b.occupied():
                issue("wolves_return",put(f,W,"F11","l"))
        if wolf_forward and f>=8910 and "wolves_return" in flags and "wolves_fire" not in flags:
            wolf=b.operators.get(W)
            if wolf and ready(wolf,f):
                issue("wolves_fire",cast(f,W))
        if 3900<=f<=4320 and actor and keeps_host:
            card=actor.handler.field.card
            if actor.handler.mode!="magazine" and "reload" not in flags and ready(actor,f):
                issue("reload",cast(f,A))
            if actor.handler.mode=="magazine" and card.ready and b.dp>=card.cost:
                if "bottom" not in flags:
                    issue("bottom",relay(f,"bottom","F6","d"))
                elif "left" not in flags and "bottom" in card.active:
                    issue("left",relay(f,"left","E6","l"))
                elif name=="follow" and "up" not in flags and "left" in card.active:
                    issue("up",relay(f,"up","E4","u"))
        if name=="follow" and f==4470 and actor and "left" in actor.handler.field.card.active:
            for token in ("left","up"):
                if token in actor.handler.field.card.active:
                    issue("remove_"+token,dict(frame=f,operator_id=A,kind="relay_withdraw",relay=token))
        if name=="follow" and 4490<=f<=4790 and actor and "remove_left" in flags and "lower" not in flags:
            card=actor.handler.field.card
            if card.ready and b.dp>=card.cost and actor.handler.mode=="magazine":
                issue("lower",relay(f,"lower","D6","l"))
        if f==5180 and actor and keeps_host:
            issue("leave",out(f,A))
        if keeps_host and f>=8400 and "return" not in flags:
            if not actor and b.ready_at[A]<=f and b.dp>=price(b,A) and (5,6) not in b.occupied():
                issue("return",put(f,A,"F7","d"))
        if f>=8400 and actor and "return" in flags and "attack" not in flags and ready(actor,f):
            issue("attack",cast(f,A))
    if keeps_host or delay_pack or ground or south_mostima:
        b.hostile.coroutines=see
    d=b.run()
    es=d["events"]
    kills={e["target"]:e["frame"] for e in es if e["kind"]=="enemy_killed"}
    reported=label or name
    record=dict(i=reported,battle=seed,map=terrain,k=d["kills"],f=d["through_frame"],stop=d["stop"],win=valid_win(d),
                sponsor=kills.get(SPONSOR),first_lasers=sum(uid in kills for uid in LASERS),
                beam_damage=round(sum(e["damage"] for e in es if e["kind"]=="beam_impact" and e.get("target") in LASERS)),
                rejects=[(e["frame"],e["reason"]) for e in es if e["kind"]=="relay_deploy_rejected"],
                actions=actions,loss=next(((e["target"],round(e["hp"])) for e in es if e["kind"]=="enemy_escaped"),None))
    if (mode in ("probe", "south-mostima", "magazine", "endurance") and name!="fixed") or record["win"]:
        future=[x for f,xs in b.actions.items() if f>d["through_frame"] for x in xs]
        req=plan(q,drop=[a["frame"] for a in q["actions"]],add=same_inputs(d)+future)
        assert run_caster_stage(tables,req)==d
        (here/f"aphris-lasers-{reported}-{seed}-{terrain}.json").write_text(
            json.dumps(dict(request=req,result=d,record=record)),encoding="utf8")
    return record


if __name__=="__main__":
    mode,tag,n=sys.argv[1],int(sys.argv[2]),int(sys.argv[3])
    seeds=[(588925228,398117685),(628155088,196929602),(1601499280,1104354708),
           (176518026,1293292991),(173282207,1076612548),(1935015943,1434738493)]
    if mode=="sample":
        seeds=list(trial_seeds(n,tag))
    if mode=="ground":
        seeds=[(752816436,1950001571),(628155088,196929602),(1601499280,1104354708),
               (798242762,1374461367),(1563377641,568253696),(805637167,499880735)]
    if mode=="south-mostima":
        seeds=[(752816436,1950001571),(628155088,196929602),(1601499280,1104354708),
               (798242762,1374461367),(1563377641,568253696),(805637167,499880735)]
    if mode=="magazine":
        seeds=[(752816436,1950001571),(628155088,196929602),(1601499280,1104354708),
               (798242762,1374461367),(1563377641,568253696),(805637167,499880735)]
    if mode=="last-wing":
        seeds=[(1493755666,294554414),(1279925605,922721892),(1698099701,1944778154),
               (736638640,1842355074),(1744616529,600459204),(1925030002,454233710)]
    names=sys.argv[4:] or ["opening","elbow","follow"]
    run_rows(here/f"aphris-lasers-{tag}-{mode}.jsonl",play,[(name,mode,a,b) for a,b in seeds for name in names],3)
