# Swings the axe at the nearest tree of the primitive test map, windowless, and prints what each swing met.
#   powershell -ExecutionPolicy Bypass -File Tools\swing_test.ps1 -Name near -Flags "-gxfell=4 -gxfellat=150" [-Shot 9] [-Fps 0]
param([string]$Name="swing",[string]$Flags="-gxfell=4",[int]$Shot=9,[int]$Fps=0,[string]$Map="/Game/Maps/AnimQA")
$Root = Split-Path $PSScriptRoot -Parent
if (Get-Process UnrealEditor -ErrorAction SilentlyContinue) { "The game or editor is open; close it first."; exit 1 }
$UE = if ($env:UE_ROOT) { $env:UE_ROOT } else { "$env:USERPROFILE\Epic Games\UE_5.9" }
$Log = "$Root\Saved\Logs\swing-$Name.log"
$Start = Get-Date
$Rate = if ($Fps -gt 0) { "-UseFixedTimeStep -FPS=$Fps" } else { "" }
$P = Start-Process "$UE\Engine\Binaries\Win64\UnrealEditor.exe" -WindowStyle Hidden -PassThru -ArgumentList "`"$Root\Wildworks.uproject`" $Map`?game=/Script/Wildworks.WWGameMode?gxplay -genesis -gxtest -gxskip -gxkit $Flags $Rate -wwshot=$Shot -game -NoSplash -RenderOffscreen -nosound -unattended -ResX=1920 -ResY=1080 -ModelContextProtocolPort=8011 -LogCmds=`"LogTemp Verbose`" -abslog=`"$Log`""
if (-not $P.WaitForExit(300000)) { Stop-Process -Id $P.Id -Force; "$Name : timed out" }
New-Item -ItemType Directory -Force "$Root\Saved\AnimQA" | Out-Null
$Pic = Get-ChildItem "$Root\Saved\Screenshots\WindowsEditor\*.png" -ErrorAction SilentlyContinue | Where-Object { $_.LastWriteTime -gt $Start } | Select-Object -Last 1
if ($Pic) { Move-Item $Pic.FullName "$Root\Saved\AnimQA\swing_$Name.png" -Force }
"== $Name ($Flags $Rate) shot=$([bool]$Pic)"
Select-String -Path $Log -Pattern "GENESIS swing|GENESIS tree|GENESIS PLAYTEST|GENESIS TEST|WW average FPS|Fatal|Ensure condition" | ForEach-Object { ($_.Line -replace '^\[[^\]]*\]\[[^\]]*\]','').Trim() } | Select-Object -First 30
