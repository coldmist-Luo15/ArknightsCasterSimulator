"""Test which front line survives the second A1 volley when the global ATK rune is released."""
from trial import *

t=PinnedTables()
r=json.loads((OUT/"tactical24/wolf24_logos_blast-request.json").read_bytes())
r["recal_rune_ids"]=["global_squadnum_2" if k=="global_pcharnum_3" else k for k in r["recal_rune_ids"] if k!="enemy_attri_atk_2"]
r["squad"]=[p for p in r["squad"] if p.get("operator") not in ("谬因","澄闪")]
r["squad"].append(dict(operator="妮芙",skill=3,module="Y"))
ny="char_4146_nymph"
mc="char_4141_marcil"
base=r["actions"]
original=run(t,r,"lowatk-base")
for n,tile,face,m_tile,log_tile in (("close","E9","LEFT","F7","D9"),("reach","D9","UP","F7","E9"),("front","F7","DOWN","E9","D9")):
    # Recycle Mostima the instant the wave has passed her, using the refund to ready the second caster.
    actions=[a for a in base if a["frame"]<4745 or a.get("operator_id")==LA]
    actions.extend([put(4600,mc,m_tile,"LEFT" if m_tile=="E9" else "DOWN"),op(4710,mc),
                    op(4860,MO,"withdraw"),put(4930,ny,tile,face),op(5350,mc,"withdraw"),
                    put(5510,LO,log_tile,"UP" if log_tile=="D9" else "LEFT"),op(5505,ny),op(5965,LO),
                    put(6390,SN,m_tile,"DOWN" if m_tile=="F7" else "LEFT"),op(6640,SN)])
    run(t,dict(r,actions=sorted(actions,key=lambda a:a["frame"])),"lowatk-"+n)
