# Releases a new Windows version to playmint.tr/game (release.sh is the Linux-era one):
#   Tools\release.ps1 0.3.0            builds and packages into ..\Build\Wildworks-Windows; nothing leaves this PC
#   Tools\release.ps1 0.3.0 -Publish   uploads that folder: players get it the next time they start the game
# Two steps on purpose: the packaged game is tried here before it goes out. The editor must be closed for the first.
param([Parameter(Mandatory)][string]$Version, [switch]$Publish)
$ErrorActionPreference = 'Stop'
$Project = Split-Path $PSScriptRoot -Parent
$UE = 'C:\Users\Cavidan\Epic Games\UE_5.9\Engine'
$Out = Join-Path (Split-Path $Project -Parent) 'Build'
$Game = Join-Path $Out 'Wildworks-Windows'
if (-not $Publish) {
	if (Get-Process UnrealEditor* -ErrorAction SilentlyContinue) { throw 'Unreal Editor is open: close it first (its code cannot be rebuilt under it).' }
	"// Written by Tools/release.ps1.`n#define WW_VERSION TEXT(`"$Version`")" | Set-Content -Encoding ascii (Join-Path $Project 'Source\Wildworks\WWVersion.h')
	New-Item -ItemType Directory -Force $Out | Out-Null
	foreach ($Old in (Join-Path $Out 'Windows'), $Game) { if (Test-Path $Old) { Remove-Item -Recurse -Force $Old } }
	& "$UE\Build\BatchFiles\Build.bat" WildworksEditor Win64 Development "-project=$Project\Wildworks.uproject" -NoHotReload -WaitMutex *> "$Out\windows-build.log"
	if ($LASTEXITCODE) { Get-Content "$Out\windows-build.log" -Tail 30; throw 'editor build failed' }
	& "$UE\Build\BatchFiles\RunUAT.bat" BuildCookRun "-project=$Project\Wildworks.uproject" -platform=Win64 -clientconfig=Shipping -nocompileeditor `
		-build -cook -stage -pak -archive "-archivedirectory=$Out" -nop4 -utf8output -unattended *> "$Out\windows.log"
	if ($LASTEXITCODE) { Get-Content "$Out\windows.log" -Tail 40; throw 'packaging failed' }
	Rename-Item (Join-Path $Out 'Windows') 'Wildworks-Windows'
	Get-ChildItem $Game -Recurse -Include 'Manifest_*.txt', '*.pdb' | Remove-Item -Force   # debug symbols: players never need them
	"packaged $Version in $Game ({0:N0} MB)" -f ((Get-ChildItem $Game -Recurse -File | Measure-Object Length -Sum).Sum / 1MB)
} else {
	python -I (Join-Path $PSScriptRoot 'publish.py') $Game windows $Version
	if ($LASTEXITCODE) { throw 'publish failed' }
}
