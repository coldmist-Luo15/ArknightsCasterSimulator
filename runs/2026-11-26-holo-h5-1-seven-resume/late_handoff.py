"""Preserve fire coverage until a protected late deployment is available."""

from dataclasses import dataclass
from math import hypot
import sys

from aphris_first_lasers import play
from aphris_first_lasers import LASERS
from experiment_rows import run_rows
from observed_timeline import B, E, J, L, M, S, T, W, cast, here, price, ready
from study import A, N, out, plan, put, relay
from tools.run_caster_seeds import trial_seeds


NORTHERN_LASERS = {"w0-f11-a1-n0", "w0-f11-a2-n0"}
KEY_THREATS = NORTHERN_LASERS | {"w0-f11-a6-n0", "w0-f11-a7-n0", "w0-f11-a9-n0", "w0-f11-a10-n0",
                                   "w0-f12-a0-n0", "w0-f12-a1-n0", "w0-f13-a1-n0", "w0-f13-a4-n0"}
SAVE_EYE = {"snow-reserve", "snow-reserve-east"}
WOLF_BRIDGE = {"wolves-after-beam", "wolves-front", "wolves-east-pair", "wolves-last-wave"}
END_LOCK = {"logos-south-anchor", "logos-south-fear", "logos-west-anchor"}
NYMPH = {"nymph-west", "nymph-lower"}
CHANNEL = {"channel-center", "channel-mantra"}
MOSTIMA = {"mostima-after-wings", "mostima-module-x"}
MARCILLE = {"marcille-anchor", "marcille-air"}
HIGH_SWAP = {"swap-high-toward-center", "swap-high-fire"}
SAVE_SNOW = {"save-snow-east", "save-snow-west"}
HEADINGS = {"heading-down":"d", "heading-right":"r", "heading-up":"u"}
CANNON_MUTE = {"mute-early", "mute-window"}
LOGOS_FIELD = {"logos-field-east", "logos-field-west"}
SNOW_RETURN = {"snow-return-rear", "snow-return-bait", "snow-return-south", "snow-return-dual", "snow-return-front",
               "snow-return-arc", "snow-return-key", "snow-return-twin", "snow-return-lower", "snow-return-lower-right",
               "snow-return-early", "snow-return-advance", "snow-return-dual-lead", "snow-return-dual-trail",
               "snow-return-dual-direct", "snow-return-dual-early", "snow-return-dual-follow", "snow-return-dual-reach"}
EARLY_SNOW = {"snow-return-early":6640,"snow-return-advance":6594}
DUAL_COVER = {"snow-return-dual", "snow-return-dual-lead", "snow-return-dual-trail", "snow-return-dual-direct", "snow-return-dual-early",
              "snow-return-dual-follow", "snow-return-dual-reach"}
EARLY_NORTH_TIP = {"snow-return-dual-direct", "snow-return-dual-early", "snow-return-dual-follow", "snow-return-dual-reach"}
SOUTH_AMMO = {"south-ammo", "south-ammo-cover", "south-ammo-reserve", "south-ammo-defend"}|SAVE_EYE|WOLF_BRIDGE|END_LOCK|NYMPH|MOSTIMA|MARCILLE|HIGH_SWAP|SAVE_SNOW|HEADINGS.keys()|CANNON_MUTE|LOGOS_FIELD|SNOW_RETURN


@dataclass(frozen=True)
class Ending:
    name: str

    def prepare(self, q):
        drop = [9510, 9576, 9876]
        if self.name in SNOW_RETURN:
            earlier = [6642] if self.name in EARLY_SNOW else []
            onset={"snow-return-dual-lead":9016,"snow-return-dual-trail":9046}.get(self.name)
            return plan(q,drop=drop+[7350]+earlier+([9031] if onset else []),add=[cast(onset,W)] if onset else [])
        if self.name in LOGOS_FIELD:
            return plan(q,drop=drop+[1238,2743,3988],squad={L:{"operator_id":L,"skill":3,"module":"D"}})
        if self.name in CANNON_MUTE:
            had=[4900,8656] if self.name=="mute-window" else []
            return plan(q,drop=drop+[5415]+had,runes={"enemy_silenceImmue_a":"enemy_silenceImmue_b"})
        if self.name in HEADINGS:
            return plan(q,drop=drop+[3152],add=[put(3152,W,"F11",HEADINGS[self.name])])
        if self.name in SAVE_SNOW:
            face="r" if self.name=="save-snow-east" else "l"
            return plan(q,drop=drop+[1938,2700,5415,5448,5736,7020,7350,7351],
                         add=[put(1938,T,"E5",face),put(5415,J,"F5","l"),put(7351,E,"F7","l")])
        if self.name in HIGH_SWAP:
            return plan(q,drop=drop+[7020,7350,7351],
                        add=[out(7018,S),put(7020,T,"F5","d" if self.name=="swap-high-toward-center" else "r"),
                             put(7351,E,"F7","l")])
        if self.name in MARCILLE:
            drop.extend((2899,2953,7351))
            extra=[put(2899,B,"D9","u"),out(2953,B)]
            if self.name=="marcille-air":
                extra=[extra[0],cast(2931,B),cast(2961,B),out(2998,B)]
            return plan(q,drop=drop,add=extra,squad={E:{"operator_id":B,"skill":3,"module":"Y"}})
        if self.name=="mostima-after-wings":
            drop.append(8656)
        if self.name=="mostima-module-x":
            return plan(q,drop=drop,squad={M:{"operator_id":M,"skill":3,"module":"uniequip_003_mostma","module_level":3}})
        if self.name in CHANNEL:
            turns = [put(7020,T,"F7","l")] if self.name=="channel-mantra" else []
            remove = [7020] if turns else []
            return plan(q,drop=drop+remove+[2365],squad={A:{"operator_id":A,"skill":2,"module":"Y"}},
                        add=turns+[cast(2210,A)])
        if self.name in NYMPH:
            drop+= [a["frame"] for a in q["actions"] if a["operator_id"]==T]
            tail=put(6380,N,"C6","l") if self.name=="nymph-lower" else put(7020,N,"F7","l")
            return plan(q,drop=drop,squad={T:{"operator_id":N,"skill":2,"module":"Y"}},
                        add=[put(1938,N,"E5","l"),out(2700,N),tail])
        if self.name in SAVE_EYE:
            drop.extend((7350,7351))
        if self.name in WOLF_BRIDGE:
            drop.append(9031)
        if self.name in {"wolf-ready", "wolf-air"}:
            drop.append(9031)
        if self.name in {"swap-f7-east", "swap-f7-south"}:
            face = "r" if self.name=="swap-f7-east" else "d"
            return plan(q, drop=drop + [6520, 7020],
                        add=[put(6520, A, "F7", face), put(7020, T, "E9", "l")])
        if self.name in {"finish-north-m", "late-m"}:
            drop.append(8656)
        if self.name == "device-f7":
            return plan(q, drop=drop + [5415, 7020],
                        add=[put(5755, J, "F7", "l"), put(7020, T, "E5", "r")])
        if self.name == "device-east":
            return plan(q, drop=drop + [5415], add=[put(5415, J, "E7", "l")])
        return plan(q, drop=drop)

    def act(self, b, issue, flags):
        f = b.frame
        if self.name in EARLY_NORTH_TIP and 9202<=f<=9340 and "ordinary_tip" not in flags:
            a=b.operators.get(A)
            target=b.live.get("w0-f11-a1-n0")
            min_col=4.5 if self.name=="snow-return-dual-early" else 4.85
            if a and a.handler.mode=="ordinary" and a.handler.field.card.ready and b.dp>=a.handler.field.card.cost:
                if target and not target.cursor.hidden and round(target.row)==5 and min_col<=target.col<=6.45:
                    issue("ordinary_tip",relay(f,"ordinary_tip","E7","u"))
        if self.name in SNOW_RETURN:
            self.return_snow(b,issue,flags)
            if self.name in DUAL_COVER and f>=9304:
                self.snow_cover(b,issue,flags)
                if f>=9590:
                    return
        if self.name in LOGOS_FIELD and 1200<=f<=5754:
            logos=b.operators.get(L)
            if logos and ready(logos,f):
                targets=b.targets(logos,logos.handler.skill_cells)
                if 1380<=f<=1950 and "opening_field" not in flags and targets:
                    if any(u.id=="w0-f0-a9-n0" for u in targets) or f>=1580:
                        issue("opening_field",cast(f,L))
                elif 3500<=f<=5000 and "sponsor_field" not in flags:
                    if any(t.id in LASERS or t.id.startswith(("w0-f4-","w0-f3-")) for t in targets):
                        issue("sponsor_field",cast(f,L))
        if self.name in CANNON_MUTE and 4140<=f<=9200:
            self.mute_cannons(b,issue,flags)
        if self.name in CHANNEL:
            self.channel(b,issue,flags)
        if self.name in SAVE_SNOW:
            self.save_snow(b,issue,flags)
        if self.name in MARCILLE and 7351<=f<=10400:
            self.marcille(b,issue,flags)
        if self.name in NYMPH and f>=2140:
            nymph=b.operators.get(N)
            if nymph and nymph.handler.mode is None and ready(nymph,f):
                targets=b.targets(nymph,nymph.handler.cells[1])
                if targets and not b.disarmed(targets[0]):
                    issue("fear_"+str(f),cast(f,N))
        if self.name in SOUTH_AMMO-{"south-ammo","south-ammo-cover","south-ammo-defend"} and 7724<=f<7780 and "west_b" in flags and "shift" not in flags:
            a=b.operators.get(A)
            mid=b.live.get("w0-f9-a1-n0")
            if a and a.handler.mode=="magazine" and mid and round(mid.row)>1:
                card=a.handler.field.card
                for token in ("down_b","west_b"):
                    if token in card.active:
                        issue("clear_b_"+token,dict(frame=f,operator_id=A,kind="relay_withdraw",relay=token))
                flags.add("shift")
        if self.name in SOUTH_AMMO and 8690<=f<=9540:
            self.shift_south(b,issue,flags)
        if self.name=="mostima-after-wings" and 8910<=f<=9320 and "late_key" not in flags:
            m=b.operators.get(M)
            if m and ready(m,f):
                waves={e.id for e in b.targets(m,m.handler.ranges[True])}
                if {"w0-f11-a9-n0","w0-f11-a10-n0"}<=waves or f==9320:
                    issue("late_key",cast(f,M))
        if self.name in WOLF_BRIDGE and 9080<=f<=9410 and "wolf_bridge" not in flags:
            wolf=b.operators.get(W)
            if wolf and ready(wolf,f):
                close_south=any(e.id in {"w0-f11-a9-n0","w0-f11-a10-n0"} and not e.cursor.hidden and e.hp<=18000*2**32
                               for e in b.live.values())
                close_north=any(e.id in NORTHERN_LASERS and not e.cursor.hidden and e.col>=5.3 for e in b.live.values())
                trigger=("finish_south" in flags and close_south) if self.name=="wolves-after-beam" else close_north
                fallback=9330
                if self.name in {"wolves-east-pair","wolves-last-wave"}:
                    front=b.live.get("w0-f11-a1-n0")
                    threshold,start=(4.8,9160) if self.name=="wolves-east-pair" else (5.45,9240)
                    trigger=front and not front.cursor.hidden and front.col>=threshold and f>=start
                    fallback=9410
                if trigger or f==fallback:
                    issue("wolf_bridge",cast(f,W))
        if self.name in SAVE_EYE and 8330<=f<=11200:
            self.reserve_eyja(b,issue,flags)
        if self.name in {"volcano-two", "volcano-bridge"} and 7949 <= f <= 8410:
            flags.add("eyjafjalla")
            eyja = b.operators.get(E)
            if eyja and ready(eyja,f) and "volcano_lasers" not in flags:
                targets = b.targets(eyja, eyja.handler.skill_cells)
                north = {e.id for e in targets} & NORTHERN_LASERS
                southern_cannon = any(e.id=="w0-f11-a6-n0" for e in targets)
                fire = len(north)==2 or north and f>=8385
                if self.name=="volcano-bridge":
                    fire = fire or north and southern_cannon and f>=8055
                if fire:
                    issue("volcano_lasers",cast(f,E))
        if self.name in {"wolf-ready", "wolf-air"} and 8900 <= f <= 9340 and "final_wolves" not in flags:
            wolves = b.operators.get(W)
            north_front = any(e.id in NORTHERN_LASERS and not e.cursor.hidden and e.col>=4.35
                              for e in b.live.values())
            if wolves and ready(wolves,f) and (self.name=="wolf-ready" or north_front or f==9340):
                issue("final_wolves",cast(f,W))
        if self.name in {"swap-f7-east", "swap-f7-south"} and 7492 <= f <= 9340:
            self.swapped_aim(b, issue, flags)
        if self.name == "north-direct" and 8290 <= f <= 9340:
            flags.update(("straight_north", "north_d"))
            self.bend_north(b, issue, flags)
        if self.name in {"finish-north", "finish-north-m"} and 8610 <= f <= 9340:
            self.bend_north(b, issue, flags)
        if self.name in {"finish-north-m", "late-m"} and 8740 <= f <= 9120 and "hold_mostima" not in flags:
            mostima = b.operators.get(M)
            if mostima and ready(mostima, f):
                targets = b.targets(mostima, mostima.handler.ranges[True])
                south = {e.id for e in targets} & {"w0-f11-a8-n0", "w0-f11-a9-n0", "w0-f11-a10-n0", "w0-f11-a6-n0"}
                if len(south)>=2 or f==9120:
                    issue("hold_mostima", cast(f, M))
        if not 9304 <= f <= 11100:
            return
        if self.name=="south-ammo-defend" and 9500<=f<=9700 and "put_logos" not in flags:
            self.south_screen(b,issue,flags)
        live = b.operators
        aphris = live.get(A)
        logos = live.get(L)
        if self.name in {"ordinary-relay", "screen-wolves"}|SOUTH_AMMO and aphris and f<=9580 and "ordinary_tip" not in flags:
            handler = aphris.handler
            card = handler.field.card
            if handler.mode=="ordinary" and card.ready and b.dp>=card.cost:
                north = [e for e in b.live.values() if e.id in NORTHERN_LASERS and not e.cursor.hidden and round(e.row)==5]
                source = max(north, key=lambda e: e.col, default=None)
                if source and 5.45<=source.col<=7.45:
                    cell = "E8" if source.col>=6.45 else "E7"
                    issue("ordinary_tip",relay(f,"ordinary_tip",cell,"u"))
        if aphris and ready(aphris,f) and "reload_late_aphris" not in flags:
            beam = aphris.handler.beam
            aimable = {e.id for e in b.targets(aphris, beam.cells, tile_only=True)}
            if aimable & KEY_THREATS:
                issue("reload_late_aphris",cast(f,A))
        if self.name=="hold":
            return
        if logos and ready(logos,f) and "late_logos" not in flags:
            targets = b.targets(logos,logos.handler.skill_cells)
            if targets and (targets[0].id in KEY_THREATS or f>=10030):
                issue("late_logos",cast(f,L))
        if self.name in END_LOCK or self.name=="snow-return-twin":
            self.anchor_logos(b,issue,flags)
            return
        if self.name == "screen-wolves":
            self.screen_wolves(b,issue,flags)
            return
        if f<9429 or f>10125 or logos or "put_logos" in flags or b.ready_at[L]>f or b.dp<price(b,L):
            return
        wolves_hold = any(e.id in NORTHERN_LASERS and not e.cursor.hidden and b.disarmed(e) for e in b.live.values())
        north_passed = all(e not in b.live for e in NORTHERN_LASERS)
        east = ((4,8,"E9","u"),)
        northeast = east + ((5,6,"F7","r"),)
        spots = {"wolf-window": northeast,
                 "wolf-east": east,
                 "logos-field-west": ((4,4,"E5","r"),)+northeast,
                 "backfire-e5": ((4,4,"E5","r"),),
                 "backfire-f5": ((5,4,"F5","r"),),
                 "crossfire": ((4,4,"E5","r"),(5,4,"F5","r"),(4,8,"E9","u")),
                 "device-f7": ((4,8,"E9","u"),(4,4,"E5","r")),
                 "device-east": northeast,
                 "first-available": ((4,8,"E9","u"),(5,6,"F7","r"),(4,4,"E5","r"),(3,8,"D9","u"))}
        if self.name!="first-available" and not (wolves_hold or north_passed):
            return
        for row,col,tile,face in spots.get(self.name, northeast):
            occupant=next((a.uid for a in live.values() if a.row==row and a.col==col),None)
            if occupant and (occupant!=A or f<9600 or aphris.handler.mode!="ordinary"):
                continue
            unsafe = False
            for e in b.live.values():
                if e.cursor.hidden or b.disarmed(e):
                    continue
                profile = b.hostile.profiles.get(e.key)
                if profile and profile["kind"] in ("spell","artillery"):
                    if hypot(e.row-row,e.col-col)<=profile["radius"]+.37:
                        unsafe=True
                        break
            if unsafe:
                continue
            if occupant:
                issue("left_e9",out(f,occupant))
            issue("put_logos",put(f,L,tile,face))
            break

    def shift_south(self,b,issue,flags):
        a = b.operators.get(A)
        if not a or a.handler.mode!="magazine" or "finish_south" in flags or "w0-f9-a1-n0" in b.live:
            return
        card=a.handler.field.card
        if not card.ready or b.dp<card.cost or "down_c" not in card.active or "left_d" not in card.active:
            return
        wings=[enemy for enemy in b.live.values() if enemy.id in {"w0-f11-a8-n0", "w0-f11-a9-n0", "w0-f11-a10-n0"}
               and not enemy.cursor.hidden and round(enemy.row)==2 and 3.0<=enemy.col<=7.15]
        if len(wings)<2:
            return
        center=max((u.hp for u in b.live.values() if u.id in {"w0-f11-a4-n0","w0-f11-a5-n0"}),default=0)
        limit=2600 if self.name!="south-ammo" else 0
        if self.name in {"snow-return-dual-follow","snow-return-dual-reach"}:
            m=b.operators.get(M)
            if m and m.handler.active and m.handler.finish-b.frame>=375:
                limit=4200 if self.name=="snow-return-dual-follow" else 5200
        if center>limit*2**32:
            return
        if any(r["row"]==2 and r["col"]==6 for r in card.active.values()) or (2,6) in b.occupied():
            return
        f=b.frame
        issue("drop_d7",dict(frame=f,operator_id=A,kind="relay_withdraw",relay="left_d"))
        aim="l" if sum(u.col<=6 for u in wings)>=2 else "r"
        issue("finish_south",relay(f,"aim_south","C7",aim))

    def south_screen(self,b,issue,flags):
        f=b.frame
        cannon=b.live.get("w0-f11-a6-n0")
        shot=b.hostile.states.get("w0-f11-a6-n0")
        if not cannon or not shot or not shot.release or not 1<=shot.release-f<=2:
            return
        if M not in b.operators or not any(a.uid==M for a in shot.targets) or b.disarmed(cannon):
            return
        if L in b.operators or b.ready_at[L]>f or b.dp<price(b,L) or (2,5) in b.occupied():
            return
        if hypot(cannon.row-2,cannon.col-5)>2.18:
            return
        issue("put_logos",put(f,L,"C6","r"))

    def anchor_logos(self,b,issue,flags):
        f=b.frame
        if f<9650 or L in b.operators or "put_logos" in flags or b.ready_at[L]>f or b.dp<price(b,L):
            return
        pair=[e for e in b.live.values() if e.id in {"w0-f12-a0-n0","w0-f12-a1-n0"} and not e.cursor.hidden]
        if not pair:
            return
        if self.name in {"logos-west-anchor","snow-return-twin"}:
            row,col,tile,face=4,4,"E5","r"
        else:
            row,col,tile,face=2,5,"C6","u"
        if (row,col) in b.occupied():
            return
        if any(e.id in {"w0-f11-a6-n0","w0-f11-a7-n0"} and not b.disarmed(e) and hypot(e.row-row,e.col-col)<=2.24
               for e in b.live.values() if not e.cursor.hidden):
            return
        if self.name=="logos-south-fear":
            south=[e for e in b.live.values() if e.id in {"w0-f11-a9-n0","w0-f11-a10-n0"}]
            if south and not all(b.disarmed(e) or hypot(e.row-row,e.col-col)>2.15 for e in south):
                return
        issue("put_logos",put(f,L,tile,face))

    def reserve_eyja(self,b,issue,flags):
        f=b.frame
        snow=b.operators.get(S)
        if f<=9130 and snow and "broad_snow" not in flags and ready(snow,f):
            targets=b.targets(snow,snow.handler.skill)
            if sum(u.id.startswith("w0-f11-") for u in targets)>=2:
                issue("broad_snow",cast(f,S))
        eye=b.operators.get(E)
        if eye and 9600<=f and "final_fire" not in flags and ready(eye,f):
            targets=b.targets(eye,eye.handler.skill_cells)
            if any(e.id in KEY_THREATS for e in targets):
                issue("final_fire",cast(f,E))
        if not 9540<=f<=10830 or "final_eye" in flags or eye or b.ready_at[E]>f or b.dp<price(b,E):
            return
        if self.name=="snow-reserve-east":
            tiles=((4,8,"E9","u"),(3,8,"D9","l"),(5,6,"F7","r"))
        else:
            tiles=((5,6,"F7","r"),(5,4,"F5","r"),(4,4,"E5","r"))
        danger=[(u,b.hostile.profiles[u.key]) for u in b.live.values() if u.key in b.hostile.profiles and not u.cursor.hidden and not b.disarmed(u)
                and b.hostile.profiles[u.key]["kind"] in ("artillery","spell")]
        for row,col,tile,face in tiles:
            if (row,col) in b.occupied() or any(hypot(e.row-row,e.col-col)<=p["radius"]+.42 for e,p in danger):
                continue
            issue("final_eye",put(f,E,tile,face))
            break

    def screen_wolves(self,b,issue,flags):
        f = b.frame
        if f<9860 or "put_logos" in flags or W not in b.operators or L in b.operators or b.ready_at[L]>f or b.dp<price(b,L):
            return
        if any(e.id in NORTHERN_LASERS and e.hp>4200*2**32 for e in b.live.values()):
            return
        south = [e for e in b.live.values() if e.id in {"w0-f11-a9-n0","w0-f11-a10-n0"} and not e.cursor.hidden and not b.disarmed(e)]
        for row,tile in ((4,"E9"),(3,"D9")):
            if (row,8) in b.occupied():
                continue
            if any(e.col>=7.5 and hypot(e.row-row,e.col-8)<=2.0 for e in south):
                issue("put_logos",put(f,L,tile,"u"))
                break

    def channel(self,b,issue,flags):
        f=b.frame
        a=b.operators.get(A)
        if not a:
            return
        flags.add("magazine_open")
        if 2840<=f<3054 and "opening_again" not in flags and "w0-f0-a9-n0" in b.live and ready(a,f):
            gun=b.live["w0-f0-a9-n0"]
            if round(gun.row)==5:
                issue("opening_again",cast(f,A))
        if f<7330:
            return
        c=a.handler.field.card
        mid=b.live.get("w0-f9-a1-n0")
        if mid and "center_channel" not in flags and c.ready and b.dp>=c.cost:
            issue("center_channel",relay(f,"channel_spine","E7","d"))
        if not mid and "channel_spine" in c.active and "pull_channel" not in flags:
            issue("pull_channel",dict(frame=f,operator_id=A,kind="relay_withdraw",relay="channel_spine"))
        if not mid and "north_channel" not in flags and c.ready and b.dp>=c.cost:
            issue("north_channel",relay(f,"channel_north","E7","u"))
        if ready(a,f):
            beam=a.handler.beam.cells
            targets=b.targets(a,beam,tile_only=True)
            if any(e.id.startswith(("w0-f9-","w0-f11-","w0-f12-","w0-f13-")) for e in targets):
                issue("channel_"+str(f),cast(f,A))

    def marcille(self,b,issue,flags):
        f=b.frame
        a=b.operators.get(B)
        if not a:
            if f<=7850 and "marcille_late" not in flags and b.ready_at[B]<=f and b.dp>=price(b,B) and (5,4) not in b.occupied():
                issue("marcille_late",put(f,B,"F5","r"))
            return
        if not ready(a,f):
            return
        hit=b.targets(a,a.handler.blast)
        if 7420<=f<=7840 and "short_chant" not in flags:
            if any(e.id.startswith(("w0-f9-", "w0-f11-")) for e in hit):
                issue("short_chant",cast(f,B))
                issue("short_stop",cast(f+125,B))
        elif 7900<=f<=8190 and "cannon_chant" not in flags:
            if any(e.id.startswith("w0-f11-") and e.row>=4 for e in hit) or f>=8110:
                issue("cannon_chant",cast(f,B))
                issue("cannon_stop",cast(8273,B))
        elif f>=8520 and "follow_chant" not in flags and any(e.id in KEY_THREATS for e in hit):
            issue("follow_chant",cast(f,B))

    def save_snow(self,b,issue,flags):
        f=b.frame
        manta=b.operators.get(T)
        if 4210<=f<=5100 and manta and ready(manta,f) and "upper_hold" not in flags:
            if any(u.id.startswith(("w0-f5-","w0-f6-","w0-f3-")) for u in b.targets(manta,manta.handler.wide)):
                issue("upper_hold",cast(f,T))
        if f<9370 or f>10900:
            return
        snow=b.operators.get(S)
        if snow and "end_snow_skill" not in flags and ready(snow,f):
            if any(e.id in KEY_THREATS for e in b.targets(snow,snow.handler.skill)):
                issue("end_snow_skill",cast(f,S))
        if "end_snow" in flags or snow or b.ready_at[S]>f or b.dp<price(b,S):
            return
        slots=((5,4,"F5","r"),(4,4,"E5","r"),(5,6,"F7","d"))
        active=[u for u in b.live.values() if not u.cursor.hidden and not b.disarmed(u) and u.key in b.hostile.profiles]
        for row,col,tile,face in slots:
            if (row,col) not in b.occupied() and not any(b.hostile.profiles[u.key]["kind"] in ("artillery","spell") and
                    hypot(u.row-row,u.col-col)<=b.hostile.profiles[u.key]["radius"]+.35 for u in active):
                issue("end_snow",put(f,S,tile,face))
                break

    def return_snow(self,b,issue,flags):
        f=b.frame
        snow=b.operators.get(S)
        if self.name in EARLY_SNOW:
            wolf=b.operators.get(W)
            if 6280<=f<=6590 and wolf and "take_snow_lane" not in flags and ready(wolf,f):
                if any(e.id.startswith("w0-f7-") and not e.cursor.hidden for e in b.live.values()):
                    issue("take_snow_lane",cast(f,W))
            if f==EARLY_SNOW[self.name] and snow and "take_snow_lane" in flags:
                issue("early_snow_out",out(f,S))
        if 6781<=f<=7200 and snow and "early_snow_out" not in flags:
            if not snow.handler.active or self.name=="snow-return-front" and f==6781:
                issue("early_snow_out",out(f,S))
        if not 10250<=f<=11150:
            return
        if snow and ready(snow,f) and "third_snow_skill" not in flags:
            targets=b.targets(snow,snow.handler.skill)
            if any(u.id in KEY_THREATS for u in targets):
                issue("third_snow_skill",cast(f,S))
        if snow or "third_snow" in flags or b.ready_at[S]>f or b.dp<price(b,S):
            return
        pick={"snow-return-rear":(5,4,"F5","r"),"snow-return-south":(3,8,"D9","l"),
              "snow-return-arc":(4,8,"E9","l"),"snow-return-key":(4,8,"E9","u"),
              "snow-return-twin":(4,8,"E9","l"),"snow-return-lower":(2,5,"C6","u"),
              "snow-return-lower-right":(2,5,"C6","r"),"snow-return-early":(4,8,"E9","l"),
              "snow-return-advance":(5,4,"F5","r")}.get(self.name,(5,6,"F7","r"))
        row,col,tile,face=pick
        if (row,col) not in b.occupied():
            issue("third_snow",put(f,S,tile,face))

    def snow_cover(self,b,issue,flags):
        f=b.frame
        s=b.operators.get(S)
        if not 10400<=f<=10750 or not s or L in b.operators or "cover_snow" in flags or b.ready_at[L]>f or b.dp<price(b,L):
            return
        caster=b.live.get("w0-f13-a4-n0")
        if not caster or not hypot(caster.row-4,caster.col-4)<=2.5 or (4,4) in b.occupied():
            return
        issue("cover_snow",put(f,L,"E5","r"))

    def mute_cannons(self,b,issue,flags):
        f=b.frame
        if 4140<=f<=5415 and "early_jam" not in flags and b.inventory[J] and b.dp>=40 and (4,4) not in b.occupied():
            issue("early_jam",put(f,J,"E5","l"))
        logos=b.operators.get(L)
        if 4970<=f<5754 and logos and ready(logos,f) and "before_lasers" not in flags:
            ready_enemies=b.targets(logos,logos.handler.skill_cells)
            if ready_enemies and ready_enemies[0].id in LASERS:
                issue("before_lasers",cast(f,L))
        if self.name!="mute-window":
            return
        m=b.operators.get(M)
        if m and ready(m,f):
            targets=b.targets(m,m.handler.ranges[True])
            if 4630<=f<=5510 and "laser_key" not in flags and (any(e.id in LASERS for e in targets) or f==5510):
                issue("laser_key",cast(f,M))
            if 8480<=f<=9200 and "mid_key" not in flags and any(e.id.startswith("w0-f11-") for e in targets):
                issue("mid_key",cast(f,M))

    def bend_north(self, b, issue, flags):
        f = b.frame
        a = b.operators.get(A)
        north_direct = self.name == "north-direct"
        if not a or a.handler.mode != "magazine" or "w0-f9-a1-n0" in b.live or not north_direct and (5,6) in b.occupied():
            return
        targets = [e for e in b.live.values() if e.id in NORTHERN_LASERS and not e.cursor.hidden]
        if not any(round(e.row)==5 and 1 <= e.col <= 6.4 for e in targets):
            return
        card = a.handler.field.card
        if not card.ready or b.dp < card.cost:
            return
        if "tip_north" not in flags:
            for token in ("down_b", "west_b", "down_c", "cross_c", "left_d"):
                if token in card.active:
                    issue("remove_for_north_"+token, dict(frame=f, operator_id=A,kind="relay_withdraw",relay=token))
            flags.update(("straight_north", "north_d"))
            issue("tip_north",relay(f,"up_east","E8" if north_direct else "E7","u"))
        elif "arc_north" not in flags and "up_east" in card.active:
            issue("arc_north",relay(f,"left_north","F8" if north_direct else "F7","l"))

    def swapped_aim(self, b, issue, flags):
        flags.update(("down_b", "west_b", "shift", "down_c", "cross_c", "north_d", "straight_north"))
        f = b.frame
        a = b.operators.get(A)
        if not a or a.handler.mode != "magazine":
            return
        card = a.handler.field.card
        cannon = b.live.get("w0-f9-a1-n0")
        if not cannon:
            for token in tuple(card.active):
                issue("middle_done_"+token, dict(frame=f,operator_id=A,kind="relay_withdraw",relay=token))
            return
        if self.name=="swap-f7-east":
            if "swap_down" not in flags and card.ready and b.dp>=card.cost:
                issue("swap_down",relay(f,"swap_f8","F8","d"))
            elif cannon.row<1.5 and "swap_f8" in card.active and "swap_muzzle" not in flags and card.ready and b.dp>=card.cost:
                issue("swap_muzzle",relay(f,"swap_b8","B8","l"))
            elif cannon.row>=1.5 and "swap_b8" in card.active:
                issue("remove_swap_b8",dict(frame=f,operator_id=A,kind="relay_withdraw",relay="swap_b8"))
            elif cannon.row>=1.5 and card.ready and b.dp>=card.cost:
                if "swap_cross" not in flags:
                    issue("swap_cross",relay(f,"swap_e8","E8","l"))
                elif "swap_e8" in card.active and "swap_south" not in flags:
                    issue("swap_south",relay(f,"swap_e7","E7","d"))
        elif cannon.row>=1.5 and card.ready and b.dp>=card.cost and "swap_cannon" not in flags:
            issue("swap_cannon",relay(f,"swap_c7","C7","l" if cannon.col<=6 else "r"))


def evaluate(job):
    name, stage, war, nav = job
    return play(("magazine-north-bend",stage,war,nav),
                ending=None if name=="fixed" else Ending(name),label=name)


if __name__=="__main__":
    mode,tag,n=sys.argv[1],int(sys.argv[2]),int(sys.argv[3])
    pairs=[(1787257439,1190258882),(1304586211,1361216631),(1490594182,1910113546),
           (320275938,595857295),(1493755666,294554414),(1279925605,922721892),
           (628155088,196929602),(1601499280,1104354708)]
    if mode=="sample":
        pairs=list(trial_seeds(n,tag))
    names=sys.argv[4:] or ["fixed","hold","wolf-window","first-available"]
    run_rows(here/f"late-handoff-{tag}-{mode}.jsonl",evaluate,
             [(name,mode,war,terrain) for war,terrain in pairs for name in names],4)
