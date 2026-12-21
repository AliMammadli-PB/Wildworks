                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                              @echo off
rem Opens the Unreal editor on the forest map the game plays on (Electric Dreams; pass /Game/Maps/Plains for the flat one),
rem with Epic's own MCP server running (http://127.0.0.1:8000/mcp, see .mcp.json) so Claude Code can read the editor.
rem Compiles first. Close the game before running this: the two cannot compile or hold port 8000 together.
rem   Tools\editor.bat [map]      e.g. Tools\editor.bat /Game/Levels/ElectricDreams_Env
setlocal
cd /d "%~dp0.."
if not defined UE_ROOT for /f "tokens=2,*" %%a in ('reg query "HKCU\Software\Epic Games\Unreal Engine\Builds" /v 5.9 2^>nul ^| find "REG_SZ"') do set "UE_ROOT=%%b"
if not defined UE_ROOT for /f "tokens=2,*" %%a in ('reg query "HKLM\SOFTWARE\EpicGames\Unreal Engine\5.9" /v InstalledDirectory 2^>nul ^| find "REG_SZ"') do set "UE_ROOT=%%b"
if not defined UE_ROOT set "UE_ROOT=%USERPROFILE%\Epic Games\UE_5.9"
if not exist "%UE_ROOT%\Engine\Binaries\Win64\UnrealEditor.exe" (echo Unreal Engine 5.9 not found. Set UE_ROOT. & pause & exit /b 1)
tasklist /fi "imagename eq UnrealEditor.exe" | find /i "UnrealEditor.exe" >nul && (echo Unreal is already open. Close the game or the editor first. & pause & exit /b 1)
set "MAP=%~1"
if not defined MAP set "MAP=/Game/Levels/ElectricDreams_Env"
if not exist Saved\Logs mkdir Saved\Logs
echo Compiling...
call "%UE_ROOT%\Engine\Build\BatchFiles\Build.bat" WildworksEditor Win64 Development -project="%CD%\Wildworks.uproject" -NoHotReload -WaitMutex > Saved\Logs\genesis-compile.log 2>&1
if errorlevel 1 (type Saved\Logs\genesis-compile.log | findstr /i "error" & echo Build failed: Saved\Logs\genesis-compile.log & pause & exit /b 1)
start "" "%UE_ROOT%\Engine\Binaries\Win64\UnrealEditor.exe" "%CD%\Wildworks.uproject" %MAP% -ModelContextProtocolStartServer -abslog="%CD%\Saved\Logs\Editor.log"
