#include <windows.h>
#include <dwrite_3.h>
#include <cstdio>
#include <vector>
#define OK(x) if(FAILED(x)){printf("Failure line %d\n",__LINE__);return 1;}
int main(int argc,char**argv){
IDWriteFactory *f;
OK(DWriteCreateFactory(DWRITE_FACTORY_TYPE_SHARED,__uuidof(IDWriteFactory),(IUnknown**)&f))
IDWriteRenderingParams *rp[3];
OK(f->CreateMonitorRenderingParams(MonitorFromPoint({0,0},MONITOR_DEFAULTTOPRIMARY),rp))
auto a=rp[0];
printf("gamma %.2f contrast %.2f level %.2f geometry %d mode %d\n",a->GetGamma(),a->GetEnhancedContrast(),a->GetClearTypeLevel(),a->GetPixelGeometry(),a->GetRenderingMode());
IDWriteFactory6* f6;
OK(f->QueryInterface(IID_PPV_ARGS(&f6)))
IDWriteRenderingParams3* settings[8];
for(int i=0;i<3;i++){
OK(f6->CreateCustomRenderingParams(1.8f,1.f,1.f,.5f,DWRITE_PIXEL_GEOMETRY_RGB,DWRITE_RENDERING_MODE1_NATURAL_SYMMETRIC,i==0?DWRITE_GRID_FIT_MODE_ENABLED:i==1?DWRITE_GRID_FIT_MODE_DISABLED:DWRITE_GRID_FIT_MODE_DEFAULT,settings+i))
}
IDWriteGdiInterop *gi;
OK(f->GetGdiInterop(&gi))
IDWriteBitmapRenderTarget *rt;
const int N=16,C=52,W=C*N,H=42;
OK(gi->CreateBitmapRenderTarget(nullptr,W,H,&rt))
IDWriteBitmapRenderTarget1 *r;
OK(rt->QueryInterface(IID_PPV_ARGS(&r)))
OK(r->SetPixelsPerDip(1))
auto dc=r->GetMemoryDC();
DIBSECTION dib={};
GetObject(GetCurrentObject(dc,OBJ_BITMAP),sizeof(dib),&dib);
auto bits=(DWORD*)dib.dsBm.bmBits;
if(!bits||dib.dsBm.bmBitsPixel!=32)return 2;


FILE *out=fopen(argv[1],"w"), *cfg=fopen(argv[2],"r"),*viz=fopen(argv[3],"wb");
char filename[256],label[64];float wt,grade,opt;
fprintf(out,"id,px,dark,cp,ink,blur,color,edge,holes,peak,stems,center,diff\n");
while(fscanf(cfg,"%s %s %f %f %f",label,filename,&wt,&grade,&opt)==5){
 IDWriteFontFile *file;wchar_t path[MAX_PATH],w[256];MultiByteToWideChar(CP_UTF8,0,filename,-1,w,256);GetFullPathNameW(w,MAX_PATH,path,nullptr);
 OK(f->CreateFontFileReference(path,nullptr,&file))
 IDWriteFontResource* res;
 OK(f6->CreateFontResource(file,0,&res))
 DWRITE_FONT_AXIS_VALUE axes[]={{DWRITE_FONT_AXIS_TAG_WEIGHT,wt},{(DWRITE_FONT_AXIS_TAG)DWRITE_MAKE_FONT_AXIS_TAG('G','R','A','D'),grade},{DWRITE_FONT_AXIS_TAG_OPTICAL_SIZE,opt}};
 IDWriteFontFace5* face;
 OK(res->CreateFontFace(DWRITE_FONT_SIMULATIONS_NONE,axes,wt?3:0,&face))
 static std::vector<DWORD> ref;size_t idx=0;
 for(float sz:{9.0f,10.0f,11.0f,12.0f,12.5f,13.0f,13.33f,14.0f,14.5f,15.0f,16.0f,17.0f,18.0f,20.0f,22.0f,24.0f})for(int dark=0;dark<2;dark++){
 DWORD bg=dark?0x182533:0xffffff;
 auto line=L"В    B    Время  ·  Balance";
 auto n=(UINT32)wcslen(line);std::vector<UINT32> u(line,line+n);std::vector<UINT16> glyph(n);
 OK(face->GetGlyphIndices(u.data(),n,glyph.data()))
 std::fill(bits,bits+W*H,bg);
 DWRITE_GLYPH_RUN row={face,sz,n,glyph.data()};
 OK(r->DrawGlyphRun(8,29,DWRITE_MEASURING_MODE_NATURAL,&row,settings[0],dark?0xeeeeee:0x181818,nullptr))
 GdiFlush();fwrite(bits,4,W*H,viz);
 UINT32 cp[]={97,98,99,100,101,102,103,104,105,106,107,108,109,110,111,112,113,114,115,116,117,118,119,120,121,122,65,66,67,68,69,70,71,72,73,74,75,76,77,78,79,80,81,82,83,84,85,86,87,88,89,90,1040,1041,1042,1043,1044,1045,1046,1047,1048,1049,1050,1051,1052,1053,1054,1055,1056,1057,1058,1059,1060,1061,1062,1063,1064,1065,1066,1067,1068,1069,1070,1071,1072,1073,1074,1075,1076,1077,1078,1079,1080,1081,1082,1083,1084,1085,1086,1087,1088,1089,1090,1091,1092,1093,1094,1095,1096,1097,1098,1099,1100,1101,1102,1103,1025,1105,48,49,50,51,52,53,54,55,56,57,33,34,35,36,37,38,39,40,41,42,43,44,45,46,47,58,59,60,61,62,63,64,91,92,93,94,95,96,123,124,125,126,8470,8381,8364,163,165,169,174,176,177,215,247,8212,8211,8230,171,187,8220,8221,8217,8226,8594,8592,8593,8595,8776,8800,8804,8805};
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
 fprintf(out,"%s,%.2f,%d,%d,%.4f,%.5f,%.5f,%.4f,%d,%.4f,%.4f,%.4f,%d\n",label,sz,dark,cp[first+j],ink,blur/ink,color/ink,edge,holes,peak,ink/max(1.,stems),center/ink,diff);
 }
 }
 }
 face->Release();res->Release();file->Release();
}
fclose(out);fclose(viz);}


