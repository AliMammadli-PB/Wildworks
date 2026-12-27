# Runs the first-person hand checks on the primitive test map /Game/Maps/AnimQA, windowless, one screenshot per case.
# Writes Saved\AnimQA\<case>.png and prints fps per case. The player's graphics settings file is put back afterwards.
#   powershell -ExecutionPolicy Bypass -File Tools\anim_test.ps1 [case ...]
param([string[]]$Only)   # names separated by spaces or commas; none = all
$Root = Split-Path $PSScriptRoot -Parent
$Only = @($Only + $args | ForEach-Object { $_ -split ',' } | Where-Object { $_ })
if (Get-Process UnrealEditor -ErrorAction SilentlyContinue) { "The game or editor is open; close it first."; exit 1 }
$UE = if ($env:UE_ROOT) { $env:UE_ROOT } else { "$env:USERPROFILE\Epic Games\UE_5.9" }
if (-not (Test-Path "$UE\Engine\Binaries\Win64\UnrealEditor.exe")) { "Unreal Engine 5.9 not found. Set UE_ROOT."; exit 1 }
$Cases = [ordered]@{
	idle      = "-gxskip -wwshot=9"
	walk      = "-gxskip -wwwalk -wwshot=6"
	sprint    = "-gxskip -wwwalk -wwrun -wwshot=6"
	axe       = "-gxkit -wwshot=9"
	axe_run   = "-gxkit -wwwalk -wwrun -wwshot=6"
	pick      = "-gxkit -gxpick -wwshot=9"
	craft     = "-gxkit -gxpack -wwshot=9"
	menu      = "-gxskip -wwmenu -wwshot=12"
	build     = "-gxkit -wwbuildmenu -wwshot=8"
	escape    = "-gxkit -gxescbuild -wwshot=8"
}
$Settings = "$Root\Saved\Config\WindowsEditor\GameUserSettings.ini"
if (Test-Path "$Settings.keep") { Move-Item "$Settings.keep" $Settings -Force }   # the last run was broken off: these are the player's own
if (Test-Path $Settings) { Copy-Item $Settings "$Settings.keep" -Force }
New-Item -ItemType Directory -Force "$Root\Saved\AnimQA" | Out-Null
foreach ($Name in $Cases.Keys) {
	if ($Only -and $Only -notcontains $Name) { continue }
	$Log = "$Root\Saved\Logs\animqa-$Name.log"
	$Before = Get-ChildItem "$Root\Saved\Screenshots\WindowsEditor\*.png" -ErrorAction SilentlyContinue | ForEach-Object Name
	$P = Start-Process "$UE\Engine\Binaries\Win64\UnrealEditor.exe" -WindowStyle Hidden -PassThru -ArgumentList "`"$Root\Wildworks.uproject`" /Game/Maps/AnimQA -genesis -gxtest $($Cases[$Name]) -game -NoSplash -RenderOffscreen -nosound -ResX=1920 -ResY=1080 -wwlang=1 -unattended -abslog=`"$Log`""
	if (-not $P.WaitForExit(240000)) { Stop-Process -Id $P.Id -Force; "$Name : timed out" ; continue }
	$Shot = Get-ChildItem "$Root\Saved\Screenshots\WindowsEditor\*.png" -ErrorAction SilentlyContinue | Where-Object { $Before -notcontains $_.Name } | Select-Object -Last 1
	if ($Shot) { Move-Item $Shot.FullName "$Root\Saved\AnimQA\$Name.png" -Force }
	$Fps = (Select-String -Path $Log -Pattern "WW average FPS ([\d.]+)" | Select-Object -Last 1).Matches.Groups[1].Value
	$Bad = (Select-String -Path $Log -Pattern "Error: |Fatal|Ensure condition failed" | Where-Object { $_.Line -notmatch "NGX|Streamline|DLSS" }).Count
	"{0,-8} shot={1} fps={2} errors={3}" -f $Name, [bool]$Shot, $Fps, $Bad
	if ($Name -eq 'escape' -and !(Select-String -Path $Log -SimpleMatch 'GENESIS Escape: menu=1 build=0 pack=0' -Quiet)) {
		$EscapeFailed = $true
	}
}
if (Test-Path "$Settings.keep") { Move-Item "$Settings.keep" $Settings -Force }
if ($EscapeFailed) { throw "Escape did not leave construction for the pause menu." }
