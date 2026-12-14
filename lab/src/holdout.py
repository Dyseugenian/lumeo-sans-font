import renderer as r
r.sizes=[9,10.5,11.25,12.75,13.5,14.25,15.75,16.5,19,21,23,26,28]
r.build()
p=r.b/'qa.cpp'
s=p.read_text(encoding='utf8').replace('1.8f,1.f,1.f,.5f','1.8f,.5f,.5f,1.f').replace('0xeeeeee:0x181818','0xbebebe:0x525252')
s=s.replace('a-51)/187','a-51)/139').replace('b-37)/201','b-37)/153').replace('c-24)/214','c-24)/166').replace('/231','/173')
p.write_text(s,encoding='utf8')
r.subprocess.run([str(r.b/'build.cmd')],check=True)
r.run('holdout',['Base','Screen','Blend'])
import stats
stats.sizes=r.sizes
import numpy as np
a=stats.read('holdout').reshape(5,3,len(r.sizes),2,len(r.chars),9)
t=a[:,0]
for d in [1,2]:
 v=a[:,d]
 print(d,100*(v[...,:3].mean((0,1,2,3))/t[...,:3].mean((0,1,2,3))-1),(v[...,4]!=t[...,4]).sum(),np.max(abs(v[...,0]/t[...,0]-1)),(v[...,8]>0).sum())
