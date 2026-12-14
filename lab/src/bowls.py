from rings import *
def measure(img,sz,st,d):
 bg=img[0,0].astype(float);fg=238 if d else 24
 ink=np.clip(((img[:,:22]-bg)/(fg-bg)).mean(-1),0,1)
 ys=np.arange(23)
 x=np.arange(22)+.5-2
 x=x[None,:]-(20-ys[:,None])*(.171 if st=='Italic' else 0)
 mid=(x>=sz*.225)&(x<=sz*.385)
 line=(ink*mid).sum(1)/mid.sum(1).clip(1)
 top=np.argmax(line[:int(20-sz*.51)])
 bottom=18+np.argmax(line[18:21])
 center=round((top+bottom)/2)
 k=center-1+np.argmax(line[center-1:center+2])
 inside=(x>=sz*.16)&(x<=sz*.53)
 white=(1-ink)*inside
 area=white.sum(1)
 A=area[top+1:k].sum();B=area[k+1:bottom].sum()
 # Account for partially filled rows bordering each opening
 for start,end,sign in [(top,k,1),(k,bottom,-1)]:
  pass
 def centroid(k):
  u=line[k-1:k+2]**2
  return k+(u[2]-u[0])/max(u.sum(),.01)
 m=centroid(k);t=centroid(top);bt=centroid(bottom)
 def opening(lo,hi):
  return (area*np.maximum(0,np.minimum(ys+.5,hi)-np.maximum(ys-.5,lo))).sum()
 return np.array([opening(t,m),opening(m,bt),line[k],m-t,bt-m])
def render(st):
 amts=[0,32,40,48,56,64]
 a=display([out/f'Screen-{st}.ttf']+[buildfont(st,{i:v for i in range(9,19)},'Shift'+str(v)) for v in amts[1:]])
 np.save(b/f'{st}-B.npy',a)
if __name__=='__main__':
 for st in styles:render(st)
 a=np.load(b/'Regular-B.npy')
 for i,sz in enumerate(sizes[:12]):
  print(sz,[(round(float(A/B),2),round(float(peak),2)) for A,B,peak,*_ in [measure(row[i,0],sz,'Regular',0) for row in a]])


