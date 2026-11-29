from pathlib import Path
from datetime import datetime,timezone
from collections import Counter
import re,hashlib,zipfile,json,time
base=Path('runs/2026-11-18-core-cn2791');root=base/'hot-update'
idx=(root/'index.json').read_bytes();x=json.loads(idx);catraw=(base/'hot_update_list.json').read_bytes()
catalog={r['name']:r for r in json.loads(catraw)['abInfos']}
assert hashlib.sha256(catraw).hexdigest()==x['catalog_sha256']
names=[r['file'] for r in x['archives']]
assert len(set(names))==len(names)==1118 and set(names)=={p.name for p in root.glob('*.dat')}

dest=Path('runs/2026-11-18-cn2791-base-index')
def examine(a):
 p=root/a['file']; assert p.parent==root and p.stat().st_size==a['bytes']
 with p.open('rb') as f: sha=hashlib.file_digest(f,'sha256').hexdigest()
 assert sha==a['sha256'],(p,'archive SHA',sha,a['sha256'])
 done=set();short=set();extras=0
 members={r['name']:r for r in a['members']+a['short_tag_members']};found=set()
 assert len(members)==len(a['members'])+len(a['short_tag_members'])
 with zipfile.ZipFile(p) as z:
  for e in z.infolist():
   if e.is_dir(): continue
   n=e.filename
   if n not in members: extras+=1;continue
   r=members[n];c=catalog[n];m=hashlib.md5();s=hashlib.sha256();sz=0
   with z.open(e) as f:
    while block:=f.read(1024*1024):
     m.update(block);s.update(block);sz+=len(block)
   assert sz==e.file_size==r['bytes']==c['abSize'] and s.hexdigest()==r['sha256'],(p,n,'member sha or size')
   if re.fullmatch('[0-9a-f]{32}',c['md5']):assert m.hexdigest()==c['md5'],(p,n,'md5')
   else:
    assert re.fullmatch('[0-9a-f]{4}',c['md5']) and c['md5']==r['catalog_tag'] and m.hexdigest()==r['computed_md5'] and f'{e.CRC:08x}'==r['crc32'],(p,n,'short tag')
    short.add(n)
   assert n not in done;done.add(n);found.add(n)
 assert found==set(members)

 return dict(file=p.name,bytes=p.stat().st_size,sha256=sha,member_count=len(done),short_count=len(short),extras=extras)
import sys
file_label=sys.argv[1]
selected=set(sys.argv[2:])
checks=[];errors=[];t=time.monotonic()
with (dest/(file_label+'.jsonl')).open('w',encoding='utf8') as log:
 for ix,a in enumerate(x['archives']):
  if selected and a['file'] not in selected:continue
  try:
   row=examine(a);row['ok']=True;checks.append(row)
  except Exception as error:
   row=dict(file=a['file'],ok=False,error=repr(error));errors.append(row);print(row,flush=True)
  log.write(json.dumps(row)+'\n');log.flush()
  if (ix+1)%200==0:print(ix+1,round(time.monotonic()-t,1),flush=True)
print('ok',len(checks),'errors',errors,'seconds',round(time.monotonic()-t,1),flush=True)

