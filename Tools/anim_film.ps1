# Films the first-person hands on the test map /Game/Maps/AnimQA: axe swings, the pick, empty hands, a walk and a run,
# thirty pictures a second of game time, joined into Saved\AnimQA\hands.mp4 (needs ffmpeg on the PATH).
#   powershell -ExecutionPolicy Bypass -File Tools\anim_film.ps1 [frames]
param([int]$Frames = 480)
$Root = Split-Path $PSScriptRoot -Parent
if (Get-Process UnrealEditor -ErrorAction SilentlyContinue) { "The game or editor is open; close it first."; exit 1 }
$UE = if ($env:UE_ROOT) { $env:UE_ROOT } else { "$env:USERPROFILE\Epic Games\UE_5.9" }
$Settings = "$Root\Saved\Config\WindowsEditor\GameUserSettings.ini"
if (Test-Path "$Settings.keep") { Move-Item "$Settings.keep" $Settings -Force }   # the last run was broken off: these are the player's own
if (Test-Path $Settings) { Copy-Item $Settings "$Settings.keep" -Force }
$Film = "$Root\Saved\AnimQA\film"
if (Test-Path $Film) { Remove-Item "$Film\*.png" -Force }
$P = Start-Process "$UE\Engine\Binaries\Win64\UnrealEditor.exe" -PassThru -ArgumentList "`"$Root\Wildworks.uproject`" /Game/Maps/AnimQA -genesis -gxtest -gxkit -wwfilm=$Frames -UseFixedTimeStep -FPS=30 -game -NoSplash -RenderOffscreen -nosound -ResX=1280 -ResY=720 -wwlang=1 -unattended -abslog=`"$Root\Saved\Logs\animqa-film.log`""
if (-not $P.WaitForExit(600000)) { Stop-Process -Id $P.Id -Force; "timed out" }
if (Test-Path "$Settings.keep") { Move-Item "$Settings.keep" $Settings -Force }
$Count = @(Get-ChildItem "$Film\*.png" -ErrorAction SilentlyContinue).Count
"frames: $Count"
if ($Count) { & ffmpeg -y -loglevel error -framerate 30 -i "$Film\%04d.png" -c:v libx264 -pix_fmt yuv420p -crf 20 "$Root\Saved\AnimQA\hands.mp4"; "video: $Root\Saved\AnimQA\hands.mp4" }
