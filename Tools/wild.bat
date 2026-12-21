@echo off
rem Starts the game from source on Windows (the latest compiled code, the Electric Dreams map):   Tools\wild.bat [new|fps|factory]
rem Compiles first when a source file changed. The engine is found in the registry; set UE_ROOT to use another one.
setlocal
cd /d "%~dp0.."
if not defined UE_ROOT for /f "tokens=2,*" %%a in ('reg query "HKCU\Software\Epic Games\Unreal Engine\Builds" /v 5.9 2^>nul ^| find "REG_SZ"') do set "UE_ROOT=%%b"
if not defined UE_ROOT for /f "tokens=2,*" %%a in ('reg query "HKLM\SOFTWARE\EpicGames\Unreal Engine\5.9" /v InstalledDirectory 2^>nul ^| find "REG_SZ"') do set "UE_ROOT=%%b"
if not defined UE_ROOT set "UE_ROOT=%USERPROFILE%\Epic Games\UE_5.9"
if not exist "%UE_ROOT%\Engine\Binaries\Win64\UnrealEditor.exe" (echo Unreal Engine 5.9 not found. Set UE_ROOT. & exit /b 1)
set "EXTRA="
if "%1"=="new" set "EXTRA=-gxnew"
if "%1"=="fps" set "EXTRA=-gxfps"
if "%1"=="factory" set "EXTRA=-gxfactory"
if not exist Saved\Logs mkdir Saved\Logs
call "%UE_ROOT%\Engine\Build\BatchFiles\Build.bat" WildworksEditor Win64 Development -project="%CD%\Wildworks.uproject" -NoHotReload -WaitMutex > Saved\Logs\genesis-compile.log 2>&1
if errorlevel 1 (type Saved\Logs\genesis-compile.log | findstr /i "error" & echo Build failed: Saved\Logs\genesis-compile.log & exit /b 1)
start "" "%UE_ROOT%\Engine\Binaries\Win64\UnrealEditor.exe" "%CD%\Wildworks.uproject" -genesis -game -NoSplash %EXTRA% -abslog="%CD%\Saved\Logs\Genesis.log"
