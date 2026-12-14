from stats import *
import csv
with open(out/'metrics.csv','w',newline='',encoding='utf8') as f:
 w=csv.writer(f);w.writerow(['test','mode','samples','changed','ink_pct','blur_pct','fringe_pct','holes_changed','stem_cv','peer_cv','mass_step'])
 for tag,labels,sz in [('trials','Base Quant Strong Plain Nat',sizes),('results','Base Adaptive Curve Optical Micro Fusion',sizes),('final','Base Screen Blend',sizes),('fine','Base Fine',sizes),('fine2','Base Fine',[9,10.5,11.25,12.75,13.5,14.25,15.75,16.5,19,21,23,26,28]),('holdout','Base Screen Blend',[9,10.5,11.25,12.75,13.5,14.25,15.75,16.5,19,21,23,26,28])]:
  labels=labels.split()
  data=np.loadtxt(out/f'{tag}.csv',skiprows=1,delimiter=',',usecols=range(4,13)).reshape(5,len(labels),len(sz),2,len(chars),9)
  t=data[:,0]
  for label,r in zip(labels,data.transpose(1,0,2,3,4,5)):
   mass=r[...,0]/np.array(sz)[None,:,None,None]**2
   stem=r[...,6]/np.array(sz)[None,:,None,None]
   cv=lambda x,i:(x.std(i)/x.mean(i)).mean()
   peer=np.mean([cv(mass[:,:,:,[chars.index(c) for c in group]],3) for group in ['нпи','ОO0','aeo','НH','3589']])
   pct=100*(r[...,:3].mean((0,1,2,3))/t[...,:3].mean((0,1,2,3))-1)
   row=[tag,label,mass.size,int((r[...,8]>0).sum()),*np.round(pct,4),int((r[...,4]!=t[...,4]).sum()),round(cv(stem,1),5),round(peer,5),round(abs(np.diff(np.log(mass),axis=1)).mean(),5)]
   if tag in ['final','holdout']:print(row)
   w.writerow(row)

