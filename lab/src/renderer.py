from modes import *
import string,subprocess
b=Path('work/lab')
chars=''.join(dict.fromkeys(string.ascii_letters+''.join(chr(i) for i in range(1040,1104))+'Ёё'+string.digits+string.punctuation+'№₽€£¥©®°±×÷—–…«»“”’•→←↑↓≈≠≤≥'))
sizes=[10,11,12,12.5,13,13.33,14,14.5,15,16,17,18,20,22,24]
styles=['Regular','Medium','SemiBold','Bold','Italic']
def build():
 s=Path('work/v103/qa.cpp').read_text(encoding='utf-8-sig')
 h=s[:s.index('IDWriteFontFace5*')]+s[s.index('IDWriteGdiInterop'):s.index('FILE* out=')].replace('N=32,C=128,W=C*N,H=64','N=16,C=52,W=C*N,H=42')
 h+="""
FILE *out=fopen(argv[1],"w"), *cfg=fopen(argv[2],"r"),*viz=fopen(argv[3],"wb");
char filename[256],label[64];float wt,grade,opt;
fprintf(out,"id,px,dark,cp,ink,blur,color,edge,holes,peak,stems,center,diff\\n");
while(fscanf(cfg,"%s %s %f %f %f",label,filename,&wt,&grade,&opt)==5){
 IDWriteFontFile *file;wchar_t path[MAX_PATH],w[256];MultiByteToWideChar(CP_UTF8,0,filename,-1,w,256);GetFullPathNameW(w,MAX_PATH,path,nullptr);
 OK(f->CreateFontFileReference(path,nullptr,&file))
 IDWriteFontResource* res;
 OK(f6->CreateFontResource(file,0,&res))
 DWRITE_FONT_AXIS_VALUE axes[]={{DWRITE_FONT_AXIS_TAG_WEIGHT,wt},{(DWRITE_FONT_AXIS_TAG)DWRITE_MAKE_FONT_AXIS_TAG('G','R','A','D'),grade},{DWRITE_FONT_AXIS_TAG_OPTICAL_SIZE,opt}};
 IDWriteFontFace5* face;
 OK(res->CreateFontFace(DWRITE_FONT_SIMULATIONS_NONE,axes,wt?3:0,&face))
 static std::vector<DWORD> ref;size_t idx=0;
 for(float sz:{SIZES})for(int dark=0;dark<2;dark++){
 DWORD bg=dark?0x182533:0xffffff;
 auto line=L"Вышивка · этаж 2 из 5    Quick view   08:39   75%   Жмых   8 990 ₽";
 auto n=(UINT32)wcslen(line);std::vector<UINT32> u(line,line+n);std::vector<UINT16> glyph(n);
 OK(face->GetGlyphIndices(u.data(),n,glyph.data()))
 std::fill(bits,bits+W*H,bg);
 DWRITE_GLYPH_RUN row={face,sz,n,glyph.data()};
 OK(r->DrawGlyphRun(8,29,DWRITE_MEASURING_MODE_NATURAL,&row,settings[0],dark?0xeeeeee:0x181818,nullptr))
 GdiFlush();fwrite(bits,4,W*H,viz);
 UINT32 cp[]={CHARS};
 for(int first=0;first<_countof(cp);first+=N){
 UINT16 ids[N];float adv[N];std::fill(adv,adv+N,C);UINT32 count=min(N,(int)_countof(cp)-first);
 OK(face->GetGlyphIndices(cp+first,count,ids))
 std::fill(bits,bits+W*H,bg);
 DWRITE_GLYPH_RUN run={face,sz,count,ids,adv};
 OK(r->DrawGlyphRun(8,29,DWRITE_MEASURING_MODE_NATURAL,&run,settings[0],dark?0xeeeeee:0x181818,nullptr))
 GdiFlush();
 for(unsigned j=0;j<count;j++){
 if(!ids[j]){printf("missing %d",cp[first+j]);return 4;}
 double ink=0,blur=0,color=0,edge=0,peak=0,center=0,stems=0,px[H][C]={};int holes=-1,diff=0;bool seen[H][C]={};
 for(int y=0;y<H;y++)for(int x=0;x<C;x++){
 auto p=bits[y*W+j*C+x]&0xffffff;
 if(label[0]=='B'&&label[1]=='a') {if(idx==ref.size())ref.push_back(p);else ref[idx]=p;}
 else diff+=p!=ref[idx];
 idx++;
 if(p==bg)continue;
 if(!x||!y||x==C-1||y==H-1){printf("boundary %d",cp[first+j]);return 5;}
 double a=p&255,b=(p>>8)&255,c=p>>16;
 if(dark){a=(a-51)/187;b=(b-37)/201;c=(c-24)/214;}else{a=(255-a)/231;b=(255-b)/231;c=(255-c)/231;}
 double t=px[y][x]=(a+b+c)/3;ink+=t;center+=t*y;peak=max(peak,t);blur+=4*t*(1-t);color+=max(max(a,b),c)-min(min(a,b),c);
 }
 for(int y=0;y<H;y++)for(int x=0;x<C;x++){
 double t=px[y][x];if(x&&y)edge+=abs(t-px[y-1][x])+abs(t-px[y][x-1]);
 if(t>=.5 && px[y][x-1]<.5)stems++;
 if(t>=.5||seen[y][x])continue;
 int q[C*H],end=1;q[0]=y*C+x;seen[y][x]=true;holes++;
 for(int k=0;k<end;k++)for(int l:{q[k]-1,q[k]+1,q[k]-C,q[k]+C}){
 if(l<0||l>=C*H||abs(l%C-q[k]%C)>1)continue;
 if(px[l/C][l%C]<.5&&!seen[l/C][l%C]){q[end++]=l;seen[l/C][l%C]=true;}
 }
 }
 if(!ink)return 7;
 fprintf(out,"%s,%.2f,%d,%d,%.4f,%.5f,%.5f,%.4f,%d,%.4f,%.4f,%.4f,%d\\n",label,sz,dark,cp[first+j],ink,blur/ink,color/ink,edge,holes,peak,ink/max(1.,stems),center/ink,diff);
 }
 }
 }
 face->Release();res->Release();file->Release();
}
fclose(out);fclose(viz);}
""".replace('CHARS',','.join(str(ord(c)) for c in chars)).replace('SIZES',','.join(f'{float(z)}f' for z in sizes))
 (b/'qa.cpp').write_text(h,encoding='utf8')
 (b/'build.cmd').write_text(Path('work/v103/buildqa.cmd').read_text().replace('v103','lab'))
 subprocess.run([str(b/'build.cmd')],check=True)
def run(tag,modes,extra=[]):
 lines=[]
 for st in styles:
  for m in modes:
   p=src(st) if m=='Base' else out/f'{m}-{st}.ttf'
   lines.append(f'{m}_{st} {p} 0 0 0')
 lines+=extra
 (b/f'{tag}.txt').write_text('\n'.join(lines))
 subprocess.run([str(b/'qa.exe'),str(out/f'{tag}.csv'),str(b/f'{tag}.txt'),str(b/f'{tag}.raw')],check=True)
if __name__=='__main__':
 build()
 run('trials',['Base','Quant','Strong','Plain','Nat'])
