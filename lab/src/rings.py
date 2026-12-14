from tune import *
sizes=[9]+sizes
from PIL import Image,ImageDraw,ImageFont
folder=out/'rings';folder.mkdir(exist_ok=True)
def buildfont(st,shifts,label):
 f=TTFont(out/f'Screen-{st}.ttf')
 for r in f['name'].names:
  if r.nameID in (1,3,4,6,16):r.string=r.toUnicode().replace('Screen',label).encode(r.getEncoding())
 for c in 'ВB':
  g=f['glyf'][f.getBestCmap()[ord(c)]]
  assert g.endPtsOfContours==[19,29,39],g.endPtsOfContours
  code=g.program.getBytecode()
  for px,amt in shifts.items():
   pts=[8,9,10,11,12,13,26,27,28,29,30,31,32,33]
   if amt:
    code+=bytes([75,176,px,84,88,0,176,len(pts),23,64,len(pts)+1,*pts,amt,56,89])
  g.program=prog(code)
  f['maxp'].maxSizeOfInstructions=max(f['maxp'].maxSizeOfInstructions,len(code))
 path=(folder if label=='Balance' else b)/f'{label}-{st}.ttf'
 f.save(path);return path
def display(files):
 (b/'caps.txt').write_text('\n'.join(f'Base{i} {p} 0 0 0' for i,p in enumerate(files)))
 subprocess.run([str(b/'bowl.exe'),str(b/'caps.csv'),str(b/'caps.txt'),str(b/'caps.raw')],check=True)
 return np.fromfile(b/'caps.raw',dtype='uint8').reshape(-1,len(sizes),2,42,832,4)[:,:,:,9:32,6:206,2::-1].copy()
if __name__=='__main__':
 for st in styles:
  g=TTFont(out/f'Screen-{st}.ttf')['glyf']['B'];print(st,g.endPtsOfContours)
 a=display([out/'Screen-Regular.ttf',buildfont('Regular',{i:28 for i in range(9,19)},'Test')])
 for i,size in enumerate(sizes):print(size,(a[0,i]!=a[1,i]).sum())
 Image.fromarray(np.vstack([np.hstack([arr[j,0,6:22,:15] for j in range(12)]) for arr in a])).resize((1080,192),0).save(b/'testB.png')

