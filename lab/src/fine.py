from stats import *
import renderer
s=[9,10.5,11.25,12.75,13.5,14.25,15.75,16.5,19,21,23,26,28]
def scores(tag,sz):
 data=np.loadtxt(out/f'{tag}.csv',skiprows=1,delimiter=',',usecols=range(4,13)).reshape(5,3,len(sz),2,len(chars),9)
 size=np.array(sz)[None,None,:,None,None]
 mass=data[...,0]/size**2;stem=data[...,6]/size
 return np.stack([data[...,1].mean((2,3)),(stem.std(2)/stem.mean(2)).mean(2),abs(np.diff(np.log(mass),axis=2)).mean((2,3)),data[...,2].mean((2,3))],axis=-1)
p=scores('final',sizes);q=scores('holdout',s)
delta=(p/p[:,0:1]-1)+.6*(q/q[:,0:1]-1)
for j,style in enumerate(styles):
 f=TTFont(src(style));rename(f,'Fine')
 opts=[TTFont(out/f'{label}-{style}.ttf') for label in ['Screen','Blend']]
 changes=[]
 for k,c in enumerate(chars):
  n=f.getBestCmap()[ord(c)]
  if f['glyf'][n].isComposite():continue
  cost=delta[j,:,k]@np.array([1,.35,.4,.2])
  for m in [1,2]:
   if delta[j,m,k,0]>-.002 or delta[j,m,k,1]>.025 or delta[j,m,k,2]>.025:cost[m]=1
  i=cost.argmin()
  if i:
   alt=opts[i-1];f['glyf'][n]=alt['glyf'][n];f['hmtx'][n]=alt['hmtx'][n];changes.append(c)
 print(style,len(changes),''.join(changes))
 f['maxp'].maxSizeOfInstructions=opts[0]['maxp'].maxSizeOfInstructions
 f.save(out/f'Fine-{style}.ttf')
renderer.run('fine2',['Base','Fine'])
renderer.build()
renderer.run('fine',['Base','Fine'])
