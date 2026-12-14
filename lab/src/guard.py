from tune import *
a=read('results').reshape(5,6,len(sizes),2,len(chars),9)
for j,st in enumerate(styles):
 t=a[j,0]
 def reject(i):
  r=a[j,i]
  mask=(abs(r[...,0]/t[...,0]-1)>.052)|(abs(r[...,7]-t[...,7])>.22)|(r[...,4]!=t[...,4])|(r[...,1]-t[...,1]>.04)
  return {c for c,bad in zip(chars,mask.any((0,1))) if bad}
 for label in ('Screen','Blend'):
  f=TTFont(src(st));rename(f,label)
  avoid=set('©®@')|reject(1)|set('ij.'+chr(39)+chr(34)+',…’‘”')
  if label=='Blend':avoid|=reject(5)|set('eе9MМэsg')
  base=TTFont(out/f'Adaptive-{st}.ttf')
  fused=TTFont(out/f'Fusion-{st}.ttf')
  for c in chars:
   n=f.getBestCmap()[ord(c)]
   if c in avoid:continue
   alt=base if label=='Screen' else fused
   f['glyf'][n]=alt['glyf'][n];f['hmtx'][n]=alt['hmtx'][n]
  f['maxp'].maxSizeOfInstructions=base['maxp'].maxSizeOfInstructions
  f.save(out/f'{label}-{st}.ttf')
run('final',['Base','Screen','Blend'])


