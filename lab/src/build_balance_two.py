from renderer import *
from fontTools.ttLib.tables.ttProgram import Program
import re,struct
target='ваaёыЫйijбэзsSЗФюgИЙМиMЭ'
lab=b/'r3';lab.mkdir(exist_ok=True)
final=out/'balance2';final.mkdir(exist_ok=True)
def origin(st):return out/f'rings/Balance-{st}.ttf'
def move(pts,v):
 pts=list(pts)
 return bytes([0,176,len(pts),23,64,len(pts),*pts,184])+struct.pack('>h',v)+bytes([56])
def action(c,g,m,orig):
 if not m:return orig
 if m<=2:return bytes([177,3,0 if m==1 else 100,68])+orig+bytes([185,0,3,255,156,68])
 if m==3:return b''
 v=[-40,-32,-24,-16,-8,8,16,24,32,40][m-4] if m<14 else [12,-12,24,-24][m-14]
 xy=g.coordinates
 if c=='в':
  assert g.endPtsOfContours==[16,25,34]
  return orig+move([6,7,8,9,10,23,24,25,26,27,28],v)+move([5,11,21,22,29,30],round(v/2))
 if c=='б':return orig+move(range(9,23),abs(v))+move([7,8,23],abs(v)//2) if v>0 else orig+move([27,28,29,30,31,43,44,45,46],v)
 if c in 'ёijйЙ':return orig+move(range(g.endPtsOfContours[0]+1,len(xy)),v)
 if c in 'ыЫ':return orig+move(range(g.endPtsOfContours[0]+1),v)
 if c in 'аa':
  if m>=14:return orig+move(range(g.endPtsOfContours[0]+1,len(xy)),v)
 top=max(y for x,y in xy);bottom=min(y for x,y in xy)
 if m>=14:return orig+move([i for i,(x,y) in enumerate(xy) if (y-bottom)/(top-bottom)>.68],v)
 pts=[i for i,(x,y) in enumerate(xy) if .27<(y-bottom)/(top-bottom)<.72]
 return orig+move(pts,v) if pts else orig
def gen(st,idx,choices=None):
 f=TTFont(origin(st),recalcBBoxes=False)
 label='BalanceTwo' if choices is not None else 'Try'+str(idx)
 for r in f['name'].names:
  if r.nameID in (1,3,4,6,16,25):r.string=r.toUnicode().replace('Balance',label).encode(r.getEncoding())
 for c in target:
  g=f['glyf'][f.getBestCmap()[ord(c)]]
  if g.isComposite() or not hasattr(g,'program'):continue
  orig=g.program.getBytecode()
  if choices is None:code=action(c,g,idx,orig)
  else:
   code=orig
   for px,m in choices.get(c,{}).items():
    if m:code=bytes([75,176,int(px),84,88])+action(c,g,m,orig)+bytes([27])+code+bytes([89])
  if code!=orig:
   g.program=Program();g.program.fromBytecode(code)
   f['maxp'].maxSizeOfInstructions=max(f['maxp'].maxSizeOfInstructions,len(code))
 path=final/f'BalanceTwo-{st}.ttf' if choices is not None else lab/f't{idx}-{st}.ttf'
 f.save(path);return path

def widen(f,c,dx):
 g=f['glyf'][f.getBestCmap()[ord(c)]]
 for i,(x,y) in enumerate(g.coordinates):
  if c=='ё':
   if i<40:continue
   direction=1 if i<52 else -1
  else:direction=1 if i>g.endPtsOfContours[0] else -1
  g.coordinates[i]=(x+dx*direction,y)
 g.recalcBounds(f['glyf'])
 n=f.getBestCmap()[ord(c)]
 f['hmtx'][n]=(f['hmtx'][n][0],g.xMin)

def custom(c,g,m,orig):
 if m==0 or c not in 'выЫё':return orig
 if c=='в':
  v=[-28,-32,-36][(m-1)%3];th=[4,8,12,16,20,24][(m-1)//3]
  return orig+move([6,7,8,9,10],v)+move([23,24,25],v-th)+move([26,27,28],v+th)+move([5,11,21,22,29,30],round(v/2))
 if c=='ё':
  return orig+move(range(40,64),[0,8,16,24][m%4])+move([i for i in range(40,64) if g.coordinates[i][1]>1350],(m//4)*5)
 if c in 'ыЫ':
  return orig+move(range(1,10),[8,16,24,32][m%4])+move(range(14,21),(m//4)*-8)

def beta(c,g,m,orig):
 if c!='б':return orig
 v,w=divmod(m-1,5);u=[12,20,28,36][v];d=[8,16,24,32,40][w]
 return orig+move(range(9,23),u)+move([7,8,23],u//2)+move([27,28,29,30,31,43,44,45,46],-d)

import json
first=action
def action(c,g,m,orig):
 if m>40:return beta(c,g,m-40,orig)
 if m>20:return custom(c,g,m-20,orig)
 return first(c,g,m,orig)
plans=json.loads((final/'adjustments.json').read_text(encoding='utf8'))
for j,(st,plan) in enumerate(zip(styles,plans)):
 path=gen(st,0,plan)
 f=TTFont(path)
 for c,amount in zip('ыЫё',([25,40,32,32,48][j],[10,25,25,25,48][j],32)):
  widen(f,c,amount)
 f.save(path)
