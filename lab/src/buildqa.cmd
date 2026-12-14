@call "C:\Program Files\Microsoft Visual Studio\18\Community\VC\Auxiliary\Build\vcvars64.bat" >nul
cl /nologo /utf-8 /O2 /EHsc /Fo:work\v103\qa.obj /Fe:work\v103\qa.exe work\v103\qa.cpp dwrite.lib user32.lib gdi32.lib
