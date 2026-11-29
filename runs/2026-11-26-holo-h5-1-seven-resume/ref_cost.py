"""Estimate reference input windows from measured cost digit shapes and the native cost bar."""
from pathlib import Path
from PIL import Image,ImageDraw
import av, json,sys
root=Path(__file__).resolve().parent
video=root.parent/'2026-11-26-recal-h5-1-audit/video.mp4'
def digits(a):
 # The white digits end at x950. Use the complete two-digit field with a high luma threshold.
 a=a.crop((897,374,954,406)).convert('L')
 return [frozenset((x,y) for x in range(a.width) for y in range(a.height) if a.getpixel((x,y))>=th) for th in (166,194,216)]
def digit_templates():
 times={int((24.90 if i==0 else 25.31+(i-1)*.50)*1000):10+i for i in range(11)}
 ops=sorted(times);at=iter(ops);pending=next(at);templates={};shots=[]
 with av.open(str(video)) as c:
  v=c.streams.video[0];c.seek(int(24/float(v.time_base)),stream=v)
  for frame in c.decode(v):
   if frame.time*1000<pending:continue
   a=frame.to_image();val=times[pending];sets=digits(a)
   templates[val]=sets
   shots.append((val,a.crop((895,373,956,413)).resize((122,80))))
   pending=next(at,None)
   if not pending:break
 out=Image.new('RGB',(122*len(shots),104),'white');g=ImageDraw.Draw(out)
 for i,(v,a) in enumerate(shots):g.text((122*i,1),str(v),fill='black');out.paste(a,(122*i,20))
 out.save(root/'ref-digit-training.png')
 return templates
def measure():
 samples=digit_templates();digits0={}
 # Normalize each connected digit column relative to its right edge. Compression noise is rejected by height.
 def masks(s):
  counts=[sum((x,y) in s for y in range(32)) for x in range(57)]
  groups=[];group=[]
  for x,n in enumerate(counts+[0]):
   if n>=2:group.append(x)
   elif group:groups.append(group);group=[]
  groups=[g for g in groups if len(g)>3]
  return [frozenset((x-g[-1],y) for x,y in s if x in g) for g in groups]
 for val,levels in samples.items():
  for i,s in enumerate(levels):
   m=masks(s)
   if m:digits0[i,val%10]=m[-1]
 def classify(a):
  levels=digits(a);scores=[]
  for i,l in enumerate(levels):
   m=masks(l);values=[];conf=[]
   for d in m[-2:]:
    win=min(((1-len(d&t)/max(1,len(d|t)),num) for (layer,num),t in digits0.items() if layer==i),default=(1,0))
    values.append(win[1]);conf.append(win[0])
   if values:scores.append((sum(conf)/len(conf),int(''.join(str(x) for x in values))))
  return min(scores,default=(1,-1))
 out=[];last=0
 with av.open(str(video)) as c:
  v=c.streams.video[0]
  for frame in c.decode(v):
   if frame.time<24 or frame.time<last+.086:continue
   if frame.time>420:break
   last=frame.time;a=frame.to_image();err,num=classify(a);box=a.crop((868,408,956,411)).convert('L')
   width=sum(sum(box.getpixel((x,y)) for y in range(3))>=465 for x in range(88))
   out.append((round(frame.time,3),num,round(err,3),width))
 (root/'video-cost-observed.json').write_text(json.dumps(out),encoding='utf8')
if __name__=='__main__':
 if '--full' in sys.argv:measure()
 else:digit_templates()
