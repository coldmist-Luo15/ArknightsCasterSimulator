from pinned_inputs import warm
warm()
from observed_timeline import here, RecalBattle, tables, E, J, L, S
import json
req=json.loads((here/'aphris-lasers-wolf-window-1787257439-1190258882.json').read_bytes())['request']
b=RecalBattle(tables,req)
print('tiles',[(chr(r+65)+str(c+1),b.scene.tile(r,c)['buildableType']) for (r,c) in b.tiles if b.scene.tile(r,c)['buildableType'] in ('MELEE','RANGED','ALL')],flush=True)
for k in (E,L,S,J):
 print(k,b.cards.get(k,{}).get('panel_attributes',{}), b.scene.recal.token_cards.get(k))
prev=b.hostile.coroutines
def trace():
 prev()
 if b.frame in (5415,7950,8415,8420,8431,8523,9180,9450,9714,9800):
  print(b.frame,'redeploy',b.ready_at[S],b.ready_at[E],b.ready_at[L],'dp',b.dp,'live',[(a.uid,a.row,a.col) for a in b.operators.values()],[(u.id,round(u.row,2),round(u.col,2)) for u in b.live.values() if 'f11-' in u.id or u.id=='w0-f9-a1-n0'])
 if b.frame==9714:
  print('profiles',[(k,p['radius'],p.get('splash'),p['select_at_spell']) for k,p in b.hostile.profiles.items() if p['kind']!='melee'])
b.hostile.coroutines=trace
b.run()
