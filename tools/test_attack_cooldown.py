"""Client attack intervals, animation waits, owner and summon attack clocks."""
import unittest
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile

from unicorn import UC_ARCH_ARM64, UC_MODE_ARM, Uc
from unicorn.arm64_const import UC_ARM64_REG_LR, UC_ARM64_REG_SP, UC_ARM64_REG_X0, UC_ARM64_REG_X1, UC_ARM64_REG_X2

from arkengine.animated_attack_clock import AnimatedAttackClock, RangedAttackClock, attack_interval, baked_attack_timing, timed_attack
from arkengine.area_caster_skills import execute_area_skill
from arkengine.caster_catalog import MORPHEUS, _modules, _skills, resolve_caster_loadout, target_casters
from arkengine.caster_model import _assets
from arkengine.fixed import ONE
from arkengine.mode_replay import _AttackCooldown
from arkengine.opening_replay import run_opening
from arkengine.opening_scene import PinnedTables
from arkengine.skill_recovery import READY_EPSILON
from arkengine.volley_damage import _raw_f32
from arkengine.v080_tables import V080Tables
from tools.v079_instructions import check_sites
from tools.verify_mystic_rounding import DIGEST, LIB
from tools.verify_v080_redeploy import LIBRARY as PLAYER_LIBRARY, SHA256 as V080_DIGEST
from tools.package_inputs import PackageTables
from tools.package_v080 import V080PackageTables


def timed_components(model):
    roster = target_casters(model)
    if model.data_version == "V080":
        roster = {MORPHEUS:roster[MORPHEUS]}
    seen = set()
    for uid, unit in roster.items():
        slots = [slot for slot, _, _ in _skills(model,uid,unit)]
        for slot in slots or [None]:
            evidence = _assets(model,resolve_caster_loadout(model,uid,slot))
            groups = [("owner",evidence["character"]),("skill",evidence.get("skill"))]
            groups.extend(("token",p) for p in evidence.get("tokens",{}).values())
            for kind, prefab in groups:
                if not prefab:
                    continue
                source = prefab["source"]
                for part in prefab["components"]:
                    ref = (source["member"],source["container"],part["id"])
                    if ref not in seen and {"_timeMode","_resetCdStrategy"} <= part["fields"].keys():
                        seen.add(ref)
                        yield uid, kind, source, part


class AttackCooldownTests(unittest.TestCase):
    def test_timed_ability_bindings_match_player_assets(self):
        fields = ("_timeMode","_resetCdStrategy","_animKey","_upAnimKey","_downAnimKey","_maxAnimScale",
                  "_preDelay","_specifiedPredelay","_escapeTime","_waitForAttackEvent","_cooldown","_cooldownKey",
                  "_triggerDelta")
        for model, game, expected in ((PinnedTables(),PackageTables(),(156,20,5)),
                                      (V080Tables(),V080PackageTables(),(12,1,1))):
            counts = dict(owner=0,skill=0,token=0)
            bundles = {}
            for uid, kind, source, part in timed_components(model):
                member = source["member"]
                if member not in bundles:
                    bundles[member] = game.battle_bundle(member)
                env, origin = bundles[member]
                self.assertEqual(source["sha256"],origin["sha256"])
                root = env.container[source["container"]].deref()
                raw = root.assets_file.objects[part["id"]].read_typetree()
                data = part["fields"]
                self.assertEqual({k:data[k] for k in fields if k in data},
                                 {k:raw[k] for k in fields if k in raw},(uid,part["path"]))
                counts[kind] += 1
            self.assertEqual((counts["owner"],counts["skill"],counts["token"]),expected)

    def test_freeling_attack_and_obelisk_trigger_bindings(self):
        tables = PinnedTables()
        for owner, token, trigger in (("夕", "token_10015_dusk_drgn", "SelectorTrigger"),
                                      ("蜜蜡", "token_10011_beewax_oblisk", "NeverTrigger")):
            card = resolve_caster_loadout(tables, owner, 2)
            prefab = _assets(tables, card)["tokens"][token]
            self.assertTrue(any(c["script"] == trigger and c["active"] and c["enabled"] and
                                c["path"] == "Modes/Default/Body/Attack/Trigger" for c in prefab["components"]))
            if trigger == "SelectorTrigger":
                skill = resolve_caster_loadout(tables,owner,3)
                frame = dict(kind="summon_at_impact",frame=100,has_freeling=False,can_deploy_ground=True)
                result = execute_area_skill(tables,skill,frame)["result"]
                self.assertEqual(result, dict(summon=token,attack_timing=dict(hit_delay_frames=25,repeat_frames=57)))

    def test_ranged_speed_change_preserves_cooldown_progress_and_locks_the_current_animation(self):
        tables = PinnedTables()
        card = resolve_caster_loadout(tables, "char_4133_logos", 2, "D")
        evidence = _assets(tables, card)
        for initial, changed, release, end, next_start, phase in (
            (200, 50, 8, 24, 82, "objects"), (50, 200, 16, 48, 48, "coroutines"),
        ):
            with self.subTest(initial=initial, changed=changed):
                clock = RangedAttackClock(tables, evidence, card["panel_attributes"]["baseAttackTime"])
                self.assertEqual(clock.start_shot(0, "Front", "Attack", initial)[0], release)
                for frame in range(1, next_start + 1):
                    ready = clock.ready(frame, initial if frame < 6 else changed)
                    self.assertEqual(ready, frame == next_start and phase == "objects")
                    if frame <= end:
                        self.assertEqual(clock.cast_end, end)
                    self.assertEqual(clock.finish_in_coroutines(frame), frame == next_start and phase == "coroutines")

    def test_mostima_waits_for_cooldown_after_ordinary_animation_without_frost(self):
        tables = PinnedTables()
        card = resolve_caster_loadout(tables, "char_213_mostma", 3, "Y")
        stats = card["panel_attributes"]
        step = int(tables.fixed_timestep() * ONE)
        timing = timed_attack(tables, _assets(tables, card), "Front", "Attack",
                              stats["baseAttackTime"], stats["attackSpeed"], step)
        clock = AnimatedAttackClock(step)
        clock.start(0, timing)

        self.assertEqual(timing.end_delay, 52)
        self.assertFalse(clock.finish_in_coroutines(52))
        self.assertFalse(clock.ready_in_objects(82, timing.cooldown_period))
        self.assertTrue(clock.ready_in_objects(83, timing.cooldown_period))

    def test_projected_search_matches_object_and_coroutine_updates_across_speed_changes(self):
        step = int(PinnedTables().fixed_timestep()*ONE)
        for initial, changes in ((100,{2:180,13:55,55:200}), (50,{56:180,62:90}), (175,{6:50,15:200})):
            with self.subTest(initial=initial, changes=changes):
                period = attack_interval(1.6,initial)
                cast,_ = baked_attack_timing(period,step,1.6,.5,1)
                live, projected = AnimatedAttackClock(step), AnimatedAttackClock(step)
                live.start(0,cast)
                projected.start(0,cast)
                expected = cast.repeat_frames(step)
                for frame in range(1,180):
                    if frame in changes:
                        period = attack_interval(1.6,changes[frame])
                    expected = projected.reschedule(frame,expected,period)
                    ready = live.ready_in_objects(frame,period) or live.finish_in_coroutines(frame)
                    self.assertEqual(ready, frame == expected)
                    if ready:
                        break
                else:
                    self.fail("攻击未在窗口内再次就绪")

    def test_v079_attack_interval_matches_native_fixed_point(self):
        image = LIB.read_bytes()
        self.assertEqual(hashlib.sha256(image).hexdigest(), DIGEST)
        self.check_native_interval(PinnedTables(),image, 0x26acc68, 0x26ac594,
            (0x26ac000, 0x98a2000, 0x98a5000, 0x98a6000, 0x98a7000, 0x98a9000, 0x98aa000, 0x9d7e000, 0x9d7f000),
            {0x98a9000: (-0x30000, 0x18), 0x98aa000: (-0x30000, 0x18)},
            (0xd350000, 0xd383000), (0xca7c990, 0xcaf1350, 0xca92a08, 0xcad4290))

    def test_v080_attack_interval_and_cast_end_bindings(self):
        with ZipFile(V080PackageTables().player_archive) as apk:
            image = apk.read(PLAYER_LIBRARY)
        self.assertEqual(hashlib.sha256(image).hexdigest(), V080_DIGEST)
        for site, target in ((0x27b3b3c, 0x2735ce4),  # Entity reads BattleFormula
                             (0x306bbb8, 0x306e2d8), (0x306e3e4, 0x2688c24),
                             (0x306e414, 0x99ea408), (0x306bbdc, 0x3e6ebd4)):
            word = int.from_bytes(image[site:site+4], "little")
            self.assertIn(word >> 26, (5, 37))
            self.assertEqual(site + 4 * (((word & 0x3ffffff) ^ 0x2000000) - 0x2000000), target)
        self.check_native_interval(V080Tables(),image, 0x27363b8, 0x2735ce4,
            (0x2735000, 0x2736000, 0x99ed000, 0x99ee000, 0x99ef000, 0x99f1000, 0x9ed0000),
            {0x2735000: (0x30000, 0x9b), 0x2736000: (0x30000, 0x9b)},
            (0xd527000, 0xd55b000), (0xcc3c320, 0xccb1e48, 0xcc52650, 0xcc94958))

    def check_native_interval(self, tables, image, initializer, formula, pages, slices, flags, types):
        cpu = Uc(UC_ARCH_ARM64, UC_MODE_ARM)
        cpu.mem_map(0x200000, 0x100000)

        def load_page(address, data):
            cpu.mem_map(address, 4096)
            cpu.mem_write(address, data)

        def qword(address, value):
            cpu.mem_write(address, value.to_bytes(8, "little"))

        for page in pages:
            offset, mask = slices.get(page, (0, 0))
            block = bytes(value ^ mask for value in image[page+offset:page+offset+4096])
            load_page(page, block)
        for page in flags:
            load_page(page, b"\1" * 4096)
        for i, address in enumerate(types):
            cpu.mem_map(address & ~4095, 4096)
            slot, klass = 0x220000 + i * 8, 0x221000 + i * 4096
            qword(address, slot)
            qword(slot, klass)
            qword(klass + 0xe0, 1)
            qword(klass + 0xb8, klass + 0x400)
        qword(0x222420, ONE)

        def run(address, *args):
            stop = 0x100000
            cpu.reg_write(UC_ARM64_REG_SP, 0x2fe000)
            cpu.reg_write(UC_ARM64_REG_LR, stop)
            for register, value in zip((UC_ARM64_REG_X0, UC_ARM64_REG_X1, UC_ARM64_REG_X2), args):
                cpu.reg_write(register, value)
            cpu.emu_start(address, stop, count=3000)
            return cpu.reg_read(UC_ARM64_REG_X0)

        run(initializer)  # Let the client initialize its own speed bounds.
        inputs = {(2,65), (2,130), (2.9,107), (1.6,100), (1.6,50), (1.6,57.5),
                  (2,0), (2,900), (2.1,107.5), (1.6,175), (1,100), (1.8,100), (2.5,100)}
        roster = target_casters(tables)
        source = V080PackageTables() if tables.data_version == "V080" else PackageTables()
        characters = source.read("excel/character_table.json")
        equipment = source.read("excel/battle_equip_table.json")
        if tables.data_version == "V080":
            roster = {MORPHEUS: roster[MORPHEUS]}
        else:
            self.assertEqual(len(roster),31)
            self.assertNotIn(MORPHEUS,roster)
            self.assertNotIn(MORPHEUS,characters)
        for uid, unit in roster.items():
            original = characters[uid]
            base = original["phases"][-1]["attributesKeyFrames"][-1]["data"]
            trust = original["favorKeyFrames"][-1]["data"]
            slot = next((slot for slot, _, _ in _skills(tables,uid,unit)),None)
            loadouts = [(None, None)] + [(module,level) for module,_,phases in _modules(tables,uid)
                                         for level in range(1,len(phases)+1)]
            for module,level in loadouts:
                for potential in (1, unit["maxPotentialLevel"]+1):
                    card=resolve_caster_loadout(tables,uid,slot,module,module_level=level,potential=potential)
                    panel=card["panel_attributes"]
                    bonus = sum(q["value"] for rank in original["potentialRanks"][:potential-1]
                                for q in (rank["buff"] or {}).get("attributes",{}).get("attributeModifiers",())
                                if q["attributeType"] == "ATTACK_SPEED")
                    if module:
                        bonus += sum(q["value"] for q in equipment[module]["phases"][level-1]["attributeBlackboard"]
                                     if q["key"] == "attack_speed")
                    expected = (base["baseAttackTime"]+trust["baseAttackTime"],base["attackSpeed"]+trust["attackSpeed"]+bonus)
                    self.assertEqual((panel["baseAttackTime"],panel["attackSpeed"]),expected,(uid,module,level,potential))
                    inputs.add(expected)
        for base, speed in sorted(inputs):
            with self.subTest(base=base, speed=speed):
                self.assertEqual(run(formula, _raw_f32(base), _raw_f32(speed), 0), attack_interval(base, speed))

    def test_next_shot_reaches_the_adjacent_lane_after_speed_loss(self):
        root = Path(__file__).resolve().parents[1]
        request = json.loads((root/"runs/2026-11-20-mode-replay/two-shot-request.json").read_bytes())
        request["clock"]["cost_model"] = "uniform_frames"  # Archived P146 input clock.
        request["end_frame"] = 5730
        request["actions"] = [a for a in request["actions"] if a["frame"] <= 5730]
        report = run_opening(request)
        branch, = report["mode_replay"]["scenarios"]
        events = branch["replay"]["events"]
        gains = [e["frame"] for e in events if e["kind"] == "charge_gained" and 5500 <= e["frame"]]
        volleys = [(e["frame"], e["target"]) for e in events
                   if e["kind"] == "volley_released" and 5500 <= e["frame"]]
        self.assertEqual(gains, [5546])
        self.assertEqual(volleys, [(5625, "w0-f5-a9-n0"), (5716, "w0-f5-a1-n0")])

    def test_losing_stored_speed_during_recovery(self):
        step = round(ONE / 30)
        cooldown = _AttackCooldown(5439, round(3 * ONE * 100 / 130))
        cooldown.change_period(5457, step, 3 * ONE)
        self.assertGreater(cooldown.remaining_at(5508, step), READY_EPSILON)
        self.assertGreater(cooldown.remaining_at(5523, step), READY_EPSILON)
        self.assertLess(cooldown.remaining_at(5524, step), READY_EPSILON)
        cooldown.change_period(5526, step, round(3 * ONE * 100 / 130))
        self.assertEqual(cooldown.remaining_at(5526, step), 0)

    def test_v079_cooldown_and_reset(self):
        check_sites(LIB.read_bytes(), {"cooldown": {
            0x275cf3c:"bl #0x45f975c", 0x275cf54:"bl #0x26f3b70",
            0x275d030:"bl #0x26298f0", 0x275d034:"tbnz w0, #0, #0x275d060",
            0x275d054:"ldr x9, [x8, #0x4e0]", 0x275d05c:"blr x9",
            0x262c678:"mov w1, #1", 0x262c680:"bl #0x3e3852c",
            0x262af88:"str w0, [x19, #0x64]", 0x2631ba0:"bl #0x2629f5c",
            0x2629970:"bl #0x266d684", 0x262997c:"cmp w0, w8",
            0x3e38940:"bl #0x98a6e30", 0x3e38948:"str x0, [x19, #0x18]",
            0x275d508:"bl #0x274ca04", 0x275d530:"ldr x9, [x8, #0x500]",
            0x2fbebe0:"bl #0x2ff36c0", 0x2af68b8:"b #0x2af6a08", 0x2af7100:"b #0x2af6a08",
            0x2627b40:"bl #0x2627b90", 0x2627b44:"tbz w0, #0, #0x2627b7c",
            0x2ff3780:"bl #0x3e38724", 0x3e38734:"bl #0x3e38348",
            0x3e38738:"str x19, [x20, #0x10]", 0x3e3874c:"b #0x3e38750",
            0x3e387e8:"bl #0x98a6ee4", 0x3e387f8:"bl #0x98a6e30",
            0x3e387fc:"str x0, [x19, #0x18]", 0x2ff6cac:"tbz w0, #0, #0x2ff6d08",
            0x2ff6cd4:"bl #0x2627868", 0x2ff6d04:"b #0x98a3334",
            0x2ff44ac:"tbz w0, #0, #0x2ff44d0", 0x2ff44cc:"b #0x3e3852c",
        }}, {0x2628000:-0x30000, 0x3e38000:0x10000})
