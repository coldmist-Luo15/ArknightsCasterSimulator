import sys
from pathlib import Path
import av
from PIL import Image,ImageDraw

root=Path(__file__).resolve().parent
start,stop,step=map(int,sys.argv[1:4]);times=iter(range(start,stop+1,step));at=next(times);shots=[]
with av.open(str(root.parent/'2026-11-26-recal-h5-1-audit/video.mp4')) as c:
    stream=c.streams.video[0];c.seek(int(start/float(stream.time_base)),stream=stream)
    for frame in c.decode(stream):
        if frame.time<at:continue
        shots.append((at,frame.to_image().resize((496,281))))
        at=next(times,None)
        if at is None:break
out=Image.new('RGB',(496*3,303*((len(shots)+2)//3)),'white');draw=ImageDraw.Draw(out)
for i,(ts,im) in enumerate(shots):
    x=i%3*496;y=i//3*303;out.paste(im,(x,y+21));draw.text((x+7,y+3),str(ts)+' s',fill='black')
out.save(root/f'ref-{start}-{stop}-{step}.jpg',quality=89)
