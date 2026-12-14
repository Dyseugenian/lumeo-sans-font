@call "C:\Program Files\Microsoft Visual Studio\18\Community\VC\Auxiliary\Build\vcvars64.bat" >nul
cl /nologo /utf-8 /O2 /EHsc /Fo:work\lab\bowl.obj /Fe:work\lab\bowl.exe work\lab\bowl.cpp dwrite.lib user32.lib gdi32.lib

