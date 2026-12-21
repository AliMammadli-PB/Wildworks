@echo off
rem Opens the Unreal editor on this project with Epic's own MCP server running (http://127.0.0.1:8000/mcp, see .mcp.json),
rem so Claude Code can read and drive the editor. Compiles first.   Tools\editor.bat
setlocal
cd /d "%~dp0.."
if not defined UE_ROOT for /f "tokens=2,*" %%a in ('reg query "HKLM\SOFTWARE\EpicGames\Unreal Engine\5.9" /v InstalledDirectory 2^>nul ^| find "REG_SZ"') do set "UE_ROOT=%%b"
if not defined UE_ROOT set "UE_ROOT=%USERPROFILE%\Epic Games\UE_5.9"
if not exist "%UE_ROOT%\Engine\Binaries\Win64\UnrealEditor.exe" (echo Unreal Engine 5.9 not found. Set UE_ROOT. & exit /b 1)
if not exist Saved\Logs mkdir Saved\Logs
call "%UE_ROOT%\Engine\Build\BatchFiles\Build.bat" WildworksEditor Win64 Development -project="%CD%\Wildworks.uproject" -NoHotReload -WaitMutex > Saved\Logs\genesis-compile.log 2>&1
if errorlevel 1 (type Saved\Logs\genesis-compile.log | findstr /i "error" & echo Build failed: Saved\Logs\genesis-compile.log & exit /b 1)
start "" "%UE_ROOT%\Engine\Binaries\Win64\UnrealEditor.exe" "%CD%\Wildworks.uproject" -ModelContextProtocolStartServer
