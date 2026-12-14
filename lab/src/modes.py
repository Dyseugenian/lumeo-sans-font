from pathlib import Path
from fontTools.ttLib import TTFont
from ttfautohint import ttfautohint,StemWidthMode
from io import BytesIO
root=Path('work/labrepo')
out=root/'lab'
out.mkdir(exist_ok=True)
def rename(f,label):
 for r in f['name'].names:
  if r.nameID in [1,3,4,6,16,25]:
   t=r.toUnicode().replace('Lumeo Sans','Lumeo '+label).replace('LUMEO Sans','LUMEO '+label).replace('LumeoSans','Lumeo'+label).replace('LUMEOSans','LUMEO'+label)
   r.string=t.encode(r.getEncoding())
def src(style):
 return root/f'fonts/static/LumeoSans-{style}.ttf'
if __name__=='__main__':
 for style in ['Regular','Medium','SemiBold','Bold','Italic']:
  p=src(style)
  plain=ttfautohint(in_buffer=p.read_bytes(),dehint=True)
  ref=TTFont(p)
  for label,mode in [('Plain',None),('Quant',StemWidthMode.QUANTIZED),('Strong',StemWidthMode.STRONG),('Nat',StemWidthMode.NATURAL)]:
   data=plain if mode is None else ttfautohint(in_buffer=plain,gray_stem_width_mode=mode,dw_cleartype_stem_width_mode=mode,gdi_cleartype_stem_width_mode=mode)
   f=TTFont(BytesIO(data));rename(f,label)
   if style=='Regular':
    print(label,f['name'].getDebugName(1),f['name'].getDebugName(6),[(k,len(f.getTableData(k)),f.getTableData(k)==ref.getTableData(k)) for k in ('prep','fpgm','cvt ','glyf') if k in f])
    if mode is not None:print(f.getTableData('prep')[:65])
   f.save(out/f'{label}-{style}.ttf')

