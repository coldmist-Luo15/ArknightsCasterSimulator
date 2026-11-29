from pinned_inputs import warm
warm()
from observed_timeline import here,tables,ROUTE,load
stage=tables.read("excel/crisis_v2_table.json")["recalRuneData"]["seasons"]["recalRune_season_1"]["stages"]["level_recalrune_01-03"]
chosen=load(ROUTE)["recal_rune_ids"]
for key,r in sorted(stage["runes"].items(),key=lambda t:t[1]["sortId"]):
 if r["score"] or key in chosen or key in {"enemy_speed_a","enemy_silenceImmue_b","token_build_a"}:
  effect = [(a['key'],[(x['key'],x['valueStr'] if x['valueStr'] is not None else x['value']) for x in a['blackboard']]) for a in r['packedRune']['runes']]
  print('*' if key in chosen else '-', r['score'],r['exclusiveGroupId'],key,effect)
