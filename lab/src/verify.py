from modes import *
import subprocess
for p in sorted(out.glob('*.ttf')):
 f=TTFont(p)
 assert f["name"].getDebugName(1).startswith('Lumeo ') and ' Sans' not in f["name"].getDebugName(1),p
 st=p.stem.split('-')[1]
 ref=TTFont(src(st))
 assert f.getBestCmap()==ref.getBestCmap()
 assert all(f["hmtx"][n][0]==ref["hmtx"][n][0] for n in f.getBestCmap().values()),p
 if 'fvar' in f:
  for reg in f['HVAR'].table.VarStore.VarRegionList.Region:
   assert all(x.PeakCoord==0 for x in reg.VarRegionAxis[1:])
  for n,vs in f['gvar'].variations.items():
   for t in vs:
    if set(t.axes)&{'opsz','GRAD'}:assert all(pt in (None,(0,0)) for pt in t.coordinates[-4:])
 cmd=['work/v102/tools/ots/ots-sanitize.exe',str(p),'work/lab/check.ttf']
 result=subprocess.run(cmd,capture_output=True)
 if result.returncode:print(p,result.stderr[:500]);raise ValueError
print('Validated',len(list(out.glob('*.ttf'))))
