# Releases a new Windows version to playmint.tr/game (release.sh is the Linux-era one):
#   Tools\release.ps1 0.3.0            builds and packages into ..\Build\Wildworks-Windows; nothing leaves this PC
#   Tools\release.ps1 0.3.0 -Publish   uploads that folder: players get it the next time they start the game
#   -Shown "0.9.3 b10.2"               what the game itself writes in its corner, when that is more than the number on the site. Two who play together need the same
#   -Cooked                            takes the content as it was cooked for the build before this one, from the same commit: only the game's own program is new
# Two steps on purpose: the packaged game is tried here before it goes out. The editor must be closed for the first.
param([Parameter(Mandatory)][string]$Version, [string]$Shown = $Version, [switch]$Cooked, [switch]$Publish)
$ErrorActionPreference = 'Stop'
$Launcher = Join-Path $PSScriptRoot 'launcher\WildworksLauncher.exe'
if ((Get-Item $Launcher).VersionInfo.FileVersion -ne [regex]::Match((Get-Content -Raw (Join-Path $PSScriptRoot 'launcher\launcher.rc')), '"FileVersion", "([\d.]+)"').Groups[1].Value) { throw 'The launcher is older than its source: run Tools\launcher\build.bat first.' }
$Project = Split-Path $PSScriptRoot -Parent
$UE = 'C:\Users\Cavidan\Epic Games\UE_5.9\Engine'
$Out = Join-Path (Split-Path $Project -Parent) 'Build'
$Game = Join-Path $Out 'Wildworks-Windows'
if (-not $Publish) {
	if (Get-Process UnrealEditor* -ErrorAction SilentlyContinue) { throw 'Unreal Editor is open: close it first (its code cannot be rebuilt under it).' }
	"// Written by Tools/release.ps1.`n#define WW_VERSION TEXT(`"$Shown`")" | Set-Content -Encoding ascii (Join-Path $Project 'Source\Wildworks\WWVersion.h')
	New-Item -ItemType Directory -Force $Out | Out-Null
	# What was packaged before may be the version players have: it is put aside under its own number, never thrown away here.
	if (Test-Path $Game) {
		$Was = if (Test-Path "$Game\manifest.txt") { ((Get-Content "$Game\manifest.txt" -TotalCount 1) -split ' ')[1] } else { Get-Date -Format 'yyyyMMdd-HHmmss' }
		if (Test-Path "$Game-$Was") { $Was += Get-Date -Format '-HHmmss' }
		Rename-Item $Game "Wildworks-Windows-$Was"
	}
	if (Test-Path (Join-Path $Out 'Windows')) { Remove-Item -Recurse -Force (Join-Path $Out 'Windows') }
	if (-not $Cooked) {
		& "$UE\Build\BatchFiles\Build.bat" WildworksEditor Win64 Development "-project=$Project\Wildworks.uproject" -NoHotReload -WaitMutex *> "$Out\windows-build.log"
		if ($LASTEXITCODE) { Get-Content "$Out\windows-build.log" -Tail 30; throw 'editor build failed' }
	}
	& "$UE\Build\BatchFiles\RunUAT.bat" BuildCookRun "-project=$Project\Wildworks.uproject" -platform=Win64 -clientconfig=Shipping -nocompileeditor `
		-build $(if ($Cooked) { '-skipcook' } else { '-cook' }) -stage -pak -prereqs -archive "-archivedirectory=$Out" -nop4 -utf8output -unattended *> "$Out\windows.log"
	if ($LASTEXITCODE) { Get-Content "$Out\windows.log" -Tail 40; throw 'packaging failed' }
	Rename-Item (Join-Path $Out 'Windows') 'Wildworks-Windows'
	Get-ChildItem $Game -Recurse -Include 'Manifest_*.txt', '*.pdb', 'sl.imgui.*' | Remove-Item -Force   # debug symbols: players never need them
	Get-ChildItem $Game -Recurse -Directory -Filter Development | Where-Object FullName -Match 'DLSS|Streamline|NGX' | Remove-Item -Recurse -Force   # NVIDIA's own test files, not for handing on
	# Microsoft's Visual C++ package: the setup and Wildworks.exe install it on a computer that lacks it. -prereqs should have put it there.
	$Redist = 'Engine\Extras\Redist\en-us\vc_redist.x64.exe'
	if (-not (Test-Path "$Game\$Redist")) {
		New-Item -ItemType Directory -Force (Split-Path "$Game\$Redist") | Out-Null
		Copy-Item (Join-Path (Split-Path $UE -Parent) $Redist) "$Game\$Redist"
	}
	# The launcher travels with the game, so that players' launchers renew themselves.
	New-Item -ItemType Directory -Force "$Game\Launcher" | Out-Null
	Copy-Item $Launcher "$Game\Launcher\WildworksLauncher.exe"
	"packaged $Version in $Game ({0:N0} MB)" -f ((Get-ChildItem $Game -Recurse -File | Measure-Object Length -Sum).Sum / 1MB)
} else {
	python -I (Join-Path $PSScriptRoot 'publish.py') $Game windows $Version
	if ($LASTEXITCODE) { throw 'publish failed' }
}
