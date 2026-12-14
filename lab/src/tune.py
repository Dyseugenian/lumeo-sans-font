from stats import *
from fontTools.ttLib.tables.ttProgram import Program
def prog(code):
 p=Program();p.fromBytecode(code);return p
def custom():
 data=read('trials').reshape(5,5,len(sizes),2,len(chars),9)
 report=open(out/'choices.csv','w',encoding='utf8');print('style,charCode,ppem,mode',file=report)
 for st,trial in zip(styles,data):
  f=TTFont(src(st));rename(f,'Adaptive')
  cnt=0
  for j,c in enumerate(chars):
   g=f['glyf'][f.getBestCmap()[ord(c)]]
   if not hasattr(g,'program') or not g.program.getBytecode() or g.isComposite():continue
   cmd=b''
   for i,sz in enumerate(sizes):
    if sz!=int(sz):continue
    m=trial[:3,i,:,j];a=m[0];best=.015;mode=0
    for k in (1,2):
     r=m[k];weight=abs(r[:,0]/a[:,0]-1)
     if max(weight)>.052 or max(abs(r[:,7]-a[:,7]))>.22 or any(r[:,4]!=a[:,4]) or max(r[:,2]-a[:,2])>.028:continue
     if max(r[:,1]-a[:,1])>.003 or max(abs(r[:,6]/a[:,6]-1))>.14:continue
     score=np.mean(a[:,1]-r[:,1]-.55*weight+.25*(a[:,2]-r[:,2]))
     if score>best:best=score;mode=k
    if mode:
     cmd+=bytes([75,176,int(sz),84,88,177,3,(mode-1)*100,68,89])
     print(st,ord(c),sz,mode,sep=',',file=report);cnt+=1
   if cmd:
    g.program=prog(cmd+g.program.getBytecode()+bytes([185,0,3,255,156,68]))
    f['maxp'].maxSizeOfInstructions=max(f['maxp'].maxSizeOfInstructions,len(g.program.getBytecode()))
  print(st,cnt)
  f.save(out/f'Adaptive-{st}.ttf')
 report.close()
def optical(f,small=False,curve=False):
 cmap=f.getBestCmap();modified={}
 for c in chars:
  n=cmap[ord(c)];g=f['glyf'][n]
  if g.isComposite() or not g.numberOfContours or n in modified:continue
  xy=np.array(g.coordinates,dtype=float);orig=xy.copy()
  if curve:
   start=0
   for end in g.endPtsOfContours:
    for k in range(start,end+1):
     a=k-1 if k>start else end;z=k+1 if k<end else start
     if not g.flags[k]&1 or (g.flags[a]|g.flags[z])&1:continue
     v=xy[z]-xy[a];vv=v@v
     if vv<2500:continue
     t=((xy[k]-xy[a])@v)/vv
     if .2<t<.8:
      q=xy[a]+t*v
      if 0.7<np.linalg.norm(q-xy[k])<4.1:xy[k]=q
    start=end+1
  elif small:
   if c in 'в':
    xy[17:20,1]-=9;xy[23:26,1]+=6;xy[26:29,1]-=6;xy[32:35,1]+=9
    xy[19:24,0]+=10;xy[28:33,0]+=11
   if c=='ы':
    xy[22:,0]+=10;xy[:22,0]-=5;xy[13:16,1]-=9;xy[19:22,1]+=9
   if c.islower() and g.yMax<=1150:xy[:,1]*=1.018
   if c in 'шщипнц':xy[:,0]+=(xy[:,0]-xy[:,0].mean())*.016
  else:
   if c in 'жЖКкХхXxМмМMWwAVvУуЯяДд':
    mid=(g.yMax+g.yMin)/2
    xy[:,0]+=np.sign(xy[:,0]-(g.xMin+g.xMax)/2)*np.maximum(0,1-abs(xy[:,1]-mid)/max(1,mid-g.yMin))*6
   if c in 'ОоOoСсCc0ЗзЭэеёEeввВB3589':
    center=(g.yMax+g.yMin)/2
    xy[:,1]+=np.sign(xy[:,1]-center)*np.clip((abs(xy[:,1]-center)/(g.yMax-center)-.83)/.17,0,1)*9
    if len(g.endPtsOfContours)>1:
     inside=slice(g.endPtsOfContours[0]+1,None)
     xy[inside,1]=orig[inside,1]+np.sign(orig[inside,1]-center)*3
  d=np.rint(xy-orig).astype(int)
  if d.any():
   modified[n]=d
   for k,(x,y) in enumerate(np.rint(xy).astype(int)):g.coordinates[k]=(int(x),int(y))
   g.recalcBounds(f['glyf']);f['hmtx'][n]=(f['hmtx'][n][0],g.xMin)
 return modified
if __name__=='__main__':
 custom()
 for st in styles:
  for label in ['Curve','Optical','Micro','Fusion']:
   f=TTFont(out/f'Adaptive-{st}.ttf' if label=='Fusion' else src(st));rename(f,label)
   if label=='Fusion':
    for r in f['name'].names:
     if r.nameID in (1,3,4,6,16):r.string=r.toUnicode().replace('Adaptive','Fusion').encode(r.getEncoding())
   for op in (['Curve','Optical','Micro'] if label=='Fusion' else [label]):
    ds=optical(f,op=='Micro',op=='Curve')
    if label!='Fusion':print(st,label,len(ds))
   f.save(out/f'{label}-{st}.ttf')
 run('results',['Base','Adaptive','Curve','Optical','Micro','Fusion'])

