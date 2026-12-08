"""Fixed-receiver evaluations for skills without a full portable stage replay.

Rows using projected attack/landing phases are explicitly marked as estimates.
Only damage received by this one enemy contributes to the comparison.
"""
from arkengine.animated_attack_clock import attack_interval, single_spine_melee_timing, timed_attack, timing_from_release
from arkengine.area_caster_skills import sampling_penetration
from arkengine.beewax_scene import run_beewax_cycle
from arkengine.caster_equipment_traits import _trait_values
from arkengine.caster_first_spell import _selected_clip
from arkengine.caster_model import _assets
from arkengine.core_caster_skills import _talent
from arkengine.damage import ordinary_arts_hit
from arkengine.fixed import ONE
from arkengine.marcil_mana import entry_mana
from arkengine.module_effects import active_board, talent_rows
from arkengine.mystic_timing import fixed_wait_frames
from arkengine.volley_damage import _raw_f32


def _hit(attack, resistance):
    return ordinary_arts_hit(attack_raw=_raw_f32(attack), resistance_raw=_raw_f32(resistance),
                             hp_raw=1_000_000*ONE).damage_raw/ONE


def evaluate(tables, card, start, seconds, resistance):
    uid, slot = card["operator_id"].split("_")[-1], card["skill"]
    panel = card["panel_attributes"]
    power, base, aspd = panel["atk"], panel["baseAttackTime"], panel["attackSpeed"]
    evidence = _assets(tables, card)
    board = {b["key"]:b["value"] for b in (card["skill_row"] or {}).get("blackboard", [])}
    dt = tables.fixed_timestep()
    step = _raw_f32(dt)
    frames = max(900, round(seconds*30))
    impacts = []

    def clock(action="Attack", period=base, speed=aspd):
        timing = timed_attack(tables, evidence, "Front", action, period, speed, step)
        return timing.hit_delay, timing.repeat_frames(step)

    def strikes(first, end, period, attack, res=resistance):
        impacts.extend((tick, _hit(attack, res)) for tick in range(first, end, period))

    method = "estimate"
    if uid == "beewax" and slot == 1:
        # The caster is disarmed outside the skill. Shifting the local readiness
        # and button together leaves every impact relative to the press unchanged.
        target = dict(row=3, col=4, radius=.15, eligible=True, hp_q32=1_000_000*ONE, resistance_q32=resistance*ONE)
        scene = dict(frame=0, end_frame=start+frames, placement=dict(row=3, col=3, direction="RIGHT"),
                     rows=7, cols=8, targets={"target":target})
        report = run_beewax_cycle(tables, card, scene)
        button = next(e["frame"] for e in report["events"] if e["kind"]=="skill_button")
        for e in report["events"]:
            if e["kind"]=="area_arts_damage":
                impacts.append((e["frame"]-button, e["hits"]["target"]["damage_q32"]/ONE))
        method, note = "local", "固定靶调用一技能完整循环，关技能恢复缴械。"
    elif uid == "beewax":
        delay, period = clock("Skill_Loop")
        begin = fixed_wait_frames(_selected_clip(tables,evidence,"Skill_Begin","Front")[0]["duration"]/dt)
        strikes(begin+delay+1, begin+round(seconds*30), period, power)
        impacts.append((begin, _hit(power*board["atk_scale"], resistance)))
        note = "方尖碑落在靶格，计算出现冲击和本体群攻。落碑帧按起手动作估算。"
    elif uid in ("durin","aphris","marcil"):
        delay, period = clock()
        if uid == "aphris":
            power *= 1+board["atk"]
            resistance = max(0, resistance-sampling_penetration(card,evidence))
            note = "一技能已自动开启，未手动放中继器；按直线射速估算着弹。"
        elif uid == "marcil":
            mana = entry_mana(tables,card,evidence,dict(frame=1),None)[0] - board["sp_cost"]
            talent = active_board(talent_rows(card["module_phase"],0,"1",card["base_talents"][:1]),
                                  card["elite"],card["level"],card["potential"])
            power *= 1 + board["atk"] + (talent["atk"] if mana>=talent["sp"] else 0)
            note = "按首次使魔已完成吟唱、尚未手动关闭升级估算；剩余魔力计入自身天赋。"
        else:
            note = "按普攻动作和一格弹道估算命中时点。"
        # Approximate contact on the first approach, then retain attack phase across the window.
        strikes(-120+delay+3, frames, period, power, resistance)
    elif uid == "hamoni":
        from arkengine.harmonie_battle import run_harmonie_active_battle
        from arkengine.caster_cast import run_committed_cast
        clock_on = run_committed_cast(tables,evidence,horizon=300)["natural_end"]
        event = dict(entry="deploy",frame=0,end_frame=1000,rows=7,cols=8,
                     placement=dict(row=3,col=3,direction="RIGHT",spine_view="Front",z=-.5),
                     targets=[dict(id="target",row=3,col=4,radius=.15,route_remaining=1,blocked=False,
                                   res=resistance,hp=1_000_000,hit_offset=[0,0,-.3])])
        report = run_harmonie_active_battle(tables,card,event)
        button = next(e["frame"] for e in report["events"] if e["kind"]=="manual_skill_on_ready")
        hits = [(e["frame"]-button,e["damage_q32"]/ONE) for e in report["events"]
                if e["kind"]=="projectile_hit" and e["frame"]>=button]
        if not hits:
            raise ValueError("和弦一技能固定靶未命中")
        impacts.extend(hits)
        delay, period = clock()
        strikes(clock_on["end"]+delay+4,frames,period,power)
        note = "技能弹使用固定靶回放；靶未被阻挡，退态后的普攻落点按基础动作估算。"
    elif uid == "dusk":
        default_delay, default_period = clock()
        token_id, token = next(iter(evidence["tokens"].items()))
        stats = tables.read("excel/character_table.json")[token_id]["phases"][card["elite"]]["attributesKeyFrames"][-1]["data"]
        mods = (card["module_phase"]["tokenAttributeBlackboard"] or {}).get(token_id,[])
        token_power = stats["atk"] + sum(v["value"] for v in mods if v["key"]=="atk")
        token_timing, _ = single_spine_melee_timing(tables,token_id,token,stats)
        token_period = token_timing.repeat_frames(step)
        lifetime = round(_talent(tables,card,1)["attack@tokenduration"]*30)
        first = -120+default_delay
        last = round(seconds*30)
        extra = bool(mods)
        if slot == 1:
            # Natural SP continues between replacements. Y's live Freelings each
            # credit the owner on their own 1.5 s timer.
            spdata = card["skill_row"]["spData"]
            cost, cap = spdata["spCost"], spdata["spCost"] * spdata["maxChargeTime"]
            sp = spdata["initSp"]
            for f in range(1-start,frames):
                if (f+start-1)%30==0 and f>1-start:
                    sp=min(cap,sp+1)
                if extra and first<f<first+lifetime and (f-first)%45==0:
                    sp=min(cap,sp+2)
                if f>=first and (f-first)%default_period==0:
                    charged=sp>=cost
                    if charged:
                        sp-=cost
                    impacts.append((f,_hit(power*(board["atk_scale"] if charged else 1),resistance)))
        else:
            action = "Skill_2_Loop" if slot==2 else "Skill_3_Attack"
            delay, period = clock(action,base+board.get("base_attack_time",0),aspd+board.get("attack_speed",0))
            strikes(1+delay,last,period,power*(1+board["atk"]))
            strikes(last+default_delay+1,frames,default_period,power)
        # The first on-target summon can be refreshed in place by S3. Y's
        # second adjacent summon reaches the same cell but expires independently.
        token_first = first+token_timing.hit_delay+1
        token_expiry = first+lifetime
        if slot==3:
            final_refresh = 1 + delay + ((last-2-delay)//period)*period
            token_expiry = max(token_expiry,final_refresh+lifetime)
        strikes(token_first,min(frames,token_expiry),token_period,token_power)
        if extra:
            strikes(token_first,min(frames,first+lifetime),token_period,token_power)
        note = "无击杀叠攻；估算初次召唤与落点。靶格可召唤，Y 的第二只按相邻可接敌格，S3 仅刷新靶格上的一只。"
    elif uid == "heyak":
        cast = next(v["fields"] for v in evidence["character"]["components"]
                    if v["path"]=="Modes/S2/Body/Attack" and v["script"]=="MultiRangedAttack")
        channel = next(v["fields"]["_default"] for v in evidence["skill"]["components"]
                       if v["script"]=="ThreePartChannelingAnimation")
        ticks = lambda key: fixed_wait_frames(_selected_clip(tables,evidence,key,"Front")[0]["duration"]/dt)
        first, stop = ticks(channel["beginAnim"])+2, round(seconds*30)-ticks(channel["endAnim"])
        pre, gap = (fixed_wait_frames(cast[k]/dt) for k in ("_preDelay","_triggerDelta"))
        count = 1+cast["_additionalTimes"]
        raw = attack_interval(base,aspd)
        period = timing_from_release(raw,step,pre-1+(count-1)*gap,raw/ONE).repeat_frames(step)
        resistance = max(0,resistance-_trait_values(card).get("magic_resist_penetrate_fixed",0))
        probability, airborne = board["attack@prob"], _talent(tables,card,0)["atk_scale"]
        expiries = {0:1.}
        for attack in range(first,stop,period):
            for bullet in range(count):
                release=attack+pre-1+bullet*gap
                if release>=stop:
                    break
                f=release+3
                alive={expiry:p for expiry,p in expiries.items() if expiry>f}
                ground=1-sum(alive.values())
                alive[f+round(board["attack@levitate"]*30)]=ground*probability
                chance=sum(alive.values())
                expiries={**alive,0:1-chance}
                damage=_hit(power*board["attack@atk_scale"],resistance)
                impacts.append((f,damage*(1+chance*(airborne-1))))
        delay,period=clock()
        strikes(round(seconds*30)+delay+4,frames,period,power,resistance)
        note = "同一轻量靶吃九连发；逐弹计算浮空概率与对空天赋，弹道到达及退态后的首击取近似帧。"
    else:
        raise ValueError(f"固定靶尚未定义 {uid} S{slot}")
    values = tuple(sum(d for f,d in impacts if 0<=f<round(n*30)) for n in (10,30,seconds))
    return method, note, values
