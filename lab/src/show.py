from renderer import *
from PIL import Image,ImageDraw,ImageFont
import numpy as np
def readraw(tag):
 return np.memmap(b/f'{tag}.raw',dtype='uint8',mode='r').reshape(-1,len(sizes),2,42,832,4)[...,2::-1]
a=readraw('final');t=readraw('trials');r=readraw('results');v=readraw('axis')
def panel(title,columns,filename):
 w=354;left=134;pic=Image.new('RGB',(left+len(columns)*(w+6)+16,708),'#101923')
 draw=ImageDraw.Draw(pic)
 def label(x,y,text,n=14,color='#b2ccdc'):
  draw.text((x,y),text,font=ImageFont.truetype(str(src('Medium')),n),fill=color)
 label(18,13,title,22,'#ebf7ff')
 label(18,49,'DirectWrite   /   ClearType 50%   /   RGB   /   1 px = 1 px',14,'#74dbc7')
 for j,(name,_) in enumerate(columns):label(left+j*(w+6),86,name,17,'#ffffff')
 for k,(st,sz,d) in enumerate([(0,10,0),(0,11,0),(0,12,0),(0,13.33,0),(0,14,0),(0,15,1),(0,16,1),(0,18,1),(1,13,1),(2,14,0),(3,14,1),(4,14,0)]):
  y=119+k*32
  label(15,y+6,str(sz)+'  '+['Reg','Med','Med' if filename=='studio.png' else 'Semi','Bold','Italic'][st])
  for j,(_,fn) in enumerate(columns):
   arr=fn(st)[sizes.index(sz),d,6:36,:w]
   arr=arr.copy();blank=(arr==arr[0,0]).all((0,2));end=max([x for x in range(100,w-7) if blank[x:x+8].all()] or [w]);arr[:,end:]=arr[0,0]
   pic.paste(Image.fromarray(arr),(left+j*(w+6),y))
 label(17,518,'14 px   /   Regular   /   ×5   /   nearest neighbour',14,'#74dbc7')
 for j,(_,fn) in enumerate(columns):
  arr=fn(0)[sizes.index(14),0,12:36,5:75]
  pic.paste(Image.fromarray(arr).resize((350,120),Image.Resampling.NEAREST),(left+j*(w+6),556))
 pic.save(out/filename)
panel('LUMEO   /   01     Screen test',[(n,lambda st,k=k:a[3*st+k]) for k,n in enumerate(['1.003   ·   Natural','Screen   ·   adaptive','Blend   ·   adaptive + curves'])],'compare.png')
panel('LUMEO   /   02     Stem fitting',[(n,lambda st,k=k:t[5*st+k]) for k,n in enumerate(['Natural','Quantized','Strong','Unhinted'])],'hints.png')
panel('LUMEO   /   03     Outlines',[(n,lambda st,k=k:r[6*st+k]) for k,n in [(0,'Natural'),(2,'Curve'),(3,'Optical'),(4,'Micro')]],'outlines.png')
panel('LUMEO   /   04     Studio',[(n,lambda st,k=k:v[7*[0,2,2,3,1][st]+k]) for k,n in [(1,'Default'),(3,'GRAD +45'),(4,'opsz 9'),(6,'GRAD +15   ·   opsz 10')]],'studio.png')


fine=readraw('fine')
panel('LUMEO   /   05     Shortlist',[('1.003   ·   Natural',lambda st:a[3*st]),('Fine   ·   stability',lambda st:fine[2*st+1]),('Screen   ·   sharpness',lambda st:a[3*st+1])],'shortlist.png')
