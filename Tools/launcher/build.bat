@echo off
rem Builds WildworksLauncher.exe (also shipped as Wildworks-Setup.exe) with the Visual Studio 2022 C++ tools.
setlocal
cd /d "%~dp0"
set "VS=%ProgramFiles(x86)%\Microsoft Visual Studio\2022\BuildTools"
if not exist "%VS%" set "VS=%ProgramFiles%\Microsoft Visual Studio\2022\Community"
call "%VS%\VC\Auxiliary\Build\vcvars64.bat" >nul || exit /b 1
python make_icon.py || exit /b 1
rc /nologo /fo launcher.res launcher.rc || exit /b 1
cl /nologo /utf-8 /O1 /MT /W3 launcher.c launcher.res /Fe:WildworksLauncher.exe /link /SUBSYSTEM:WINDOWS /MANIFEST:NO wininet.lib bcrypt.lib ole32.lib shell32.lib shlwapi.lib uuid.lib user32.lib msimg32.lib gdi32.lib advapi32.lib version.lib || exit /b 1
del launcher.obj launcher.res
start "" /wait .\WildworksLauncher.exe --selftest
if errorlevel 1 (echo selftest FAILED & exit /b 1) else echo selftest ok
