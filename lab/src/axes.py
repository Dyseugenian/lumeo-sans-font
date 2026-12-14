from tune import *
from fontTools.ttLib.tables._f_v_a_r import Axis
from fontTools.ttLib.tables.otTables import VarRegionAxis,AxisRecord
from fontTools.ttLib.tables.TupleVariation import TupleVariation
def variable(style):
 f=TTFont(root/f'fonts/variable/LumeoSansVariable-{style}.ttf');rename(f,'Studio');f['gvar'].ensureDecompiled();f['cvar'].variations
 for r in f['name'].names:
  if r.nameID>=256 and ('LumeoSans' in r.toUnicode() or 'Lumeo Sans' in r.toUnicode()):r.string=r.toUnicode().replace('LumeoSans','LumeoStudio').replace('Lumeo Sans','Lumeo Studio').encode(r.getEncoding())
 for tag,name,lo,mid,hi in [('GRAD','Grade',-30,0,45),('opsz','Optical size',9,14,48)]:
  a=Axis();a.axisTag=tag;a.axisNameID=f['name'].addName(name);a.minValue=lo;a.defaultValue=mid;a.maxValue=hi;f['fvar'].axes.append(a)
  for i in f['fvar'].instances:i.coordinates[tag]=mid
  t=f['STAT'].table;ax=AxisRecord();ax.AxisTag=tag;ax.AxisNameID=a.axisNameID;ax.AxisOrdering=t.DesignAxisCount
  t.DesignAxisRecord.Axis.append(ax);t.DesignAxisCount+=1
  for k in ['HVAR','MVAR','GDEF']:
   v=f[k].table.VarStore.VarRegionList;v.RegionAxisCount+=1
   for region in v.Region:
    q=VarRegionAxis();q.StartCoord=q.PeakCoord=q.EndCoord=0;region.VarRegionAxis.append(q)
 h=f['fpgm'].program.getBytecode();assert h[-6:]==bytes([176,145,137,176,0,45])
 f['fpgm'].program=prog(h[:-3]+bytes([178,0,0,0,45]))
 h=f['prep'].program.getBytecode();assert h.count(bytes([145,32]))==1
 f['prep'].program=prog(h.replace(bytes([145,32]),bytes([145,33,33,32])))
 f['maxp'].maxStackElements+=4
 suff='Italic' if style=='Italic' else ''
 low,high=[TTFont(src(s+suff)) for s in ['Light','Medium']]
 micro=optical(TTFont(src(style)),True)
 pos=(0,1,1);neg=(-1,-1,0)
 count=0
 for n in f.getGlyphOrder():
  g=f['glyf'][n]
  if g.numberOfContours<=0:continue
  base=np.array(g.coordinates,dtype=float)
  def shift(other,amt):
   d=other['glyf'][n]
   if d.numberOfContours!=g.numberOfContours or g.endPtsOfContours!=d.endPtsOfContours or any((x^y)&1 for x,y in zip(g.flags,d.flags)):return np.zeros_like(base)
   delta=np.array(d.coordinates)-base
   delta[:,0]-=(other['hmtx'][n][0]-f['hmtx'][n][0])/2
   return delta*amt if abs(delta).max()<220 else np.zeros_like(base)
  plus=shift(high,.45);minus=shift(low,.3)
  def add(axis,region,d):
   d=np.rint(d).astype(int)
   if not d.any():return
   t=f['gvar'].variations.setdefault(n,[])
   for factor,w in [(1,None),(-1,neg),(-1,pos)]:
    spec={axis:region}
    if w:spec['wght']=w
    t.append(TupleVariation(spec,[tuple(pt) for pt in (factor*d).tolist()]+[(0,0)]*4))
  if plus.any():count+=1
  add('GRAD',pos,plus);add('GRAD',neg,minus)
  add('opsz',neg,micro.get(n,0)+plus*.23)
  add('opsz',pos,minus*.36-micro.get(n,0)*.28)
 print(style,count,flush=True)
 f.save(out/f'Studio-{style}.ttf')
if __name__=='__main__':
 for st in ('Regular','Italic'):variable(st)
 extra=[]
 for st,w,s in [('Regular',400,'Regular'),('Italic',400,'Italic'),('Medium',500,'Regular'),('Bold',700,'Regular'),('Thin',100,'Regular'),('Black',900,'Regular')]:
  extra.append(f'Base_{st} {src(st)} 0 0 0')
  for l,g,o in [('Default',0,14),('Light',-30,14),('Plus',45,14),('Small',0,9),('Display',0,48),('Mixed',15,10)]:
   extra.append(f'{l}_{st} {out}/Studio-{s}.ttf {w} {g} {o}')
 run('axis',[],extra)


