from bowls import *
import zipfile,shutil
dest=Path('outputs/LUMEO-Lab')
plans=[{10:36,11:36},{10:40,11:36,17:16,18:24},{10:32,11:32,18:32},{10:40,11:32,18:32},{10:32,11:32,12:12,13:16,16:12,17:16}]
files=[]
for st,plan in zip(styles,plans):
 path=buildfont(st,plan,'Balance')
 subprocess.run(['work/v102/tools/ots/ots-sanitize.exe',str(path),str(b/'check.ttf')],check=True,capture_output=True)
 files.extend([out/f'Screen-{st}.ttf',path])
a=display(files).reshape(5,2,len(sizes),2,23,200,3)
for j,st in enumerate(styles):
 for i,sz in enumerate(sizes[:13]):
  for d in range(2):
   vals=[measure(arr[i,d],sz,st,d) for arr in a[j]]
   ratio=[round(float(v[0]/v[1]),3) for v in vals]
   if ratio[1]>1 or (j==0 and sz in [10,11]):print(st,sz,d,ratio)
pic=Image.new('RGB',(796,646),'#14202d');draw=ImageDraw.Draw(pic)
def label(x,y,t,n=16):draw.text((x,y),t,font=ImageFont.truetype(str(src('Medium')),n),fill='#dfedf4')
label(18,14,'LUMEO   /   В  B     ·     DirectWrite     ·     ClearType 50%',21)
for k,title in enumerate(['Screen   /   до','Balance   /   после']):label(154+k*315,60,title,18)
for row,(j,sz,d) in enumerate([(0,10,0),(0,11,0),(0,11,1),(1,10,0),(2,11,1),(3,10,0),(4,11,1),(0,12,0)]):
 y=97+row*66
 label(15,y+20,styles[j]+'  '+str(sz),14)
 for k in [0,1]:
  arr=a[j,k,sizes.index(sz),d]
  x=154+315*k
  pic.paste(Image.fromarray(arr[11:23,:12]).resize((60,60),0),(x,y))
  slab=Image.new('RGB',(230,60),tuple(arr[0,0]));slab.paste(Image.fromarray(arr[:,:200]),(12,16));pic.paste(slab,(x+62,y))
pic.save(dest/'Balance-B.png')
shutil.copy(root/'OFL.txt',folder)
with zipfile.ZipFile(dest/'Balance-B.zip','w',zipfile.ZIP_DEFLATED) as z:
 for p in folder.iterdir():z.write(p,p.name)
 z.write(dest/'Balance-B.png','Balance-B.png')


