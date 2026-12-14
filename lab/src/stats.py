from renderer import *
import numpy as np
def read(tag):
 return np.loadtxt(out/f'{tag}.csv',skiprows=1,delimiter=',',usecols=range(4,13)).reshape(-1,len(sizes),2,len(chars),9)
if __name__=='__main__':
 print(len(chars))
 a=read('trials')
 for r in a[:5]:print(r.mean((0,1,2)),(r[...,8]>0).sum())
 print((a.reshape(5,5,-1,9)[:,:,:,8]>0).sum(-1))
 for st in styles:
  f=TTFont(src(st));print(st,f['name'].getDebugName(1),f['maxp'].maxSizeOfInstructions)
 print([(r.nameID,r.toUnicode()) for r in TTFont(root/'fonts/variable/LumeoSansVariable-Regular.ttf')['name'].names if r.nameID in [1,3,4,6,16,25]])
