# Two games on this PC, one the guest of the other, windowless: the host opens a world, the guest joins it, builds, fills and empties a chest, fells a tree,
# drops a thing and takes the chest down again. Both say every three seconds how their world stands; at the end the two last counts are set side by side.
#   powershell -ExecutionPolicy Bypass -File Tools\coop.ps1 [-Minutes 12] [-Picture]
# -Picture: with the free ground and the mannequin, for Saved_coopguest\Coop.png (the host as the guest sees them).
param([string]$Engine = 'C:\Users\Cavidan\Epic Games\UE_5.9', [int]$Minutes = 12, [switch]$Picture)
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot; $logs = Join-Path $root 'Saved\check'; New-Item -ItemType Directory -Force $logs | Out-Null
$small = "-game -RenderOffscreen -ResX=$(if ($Picture) { 1280 } else { 640 }) -ResY=$(if ($Picture) { 720 } else { 360 }) -nosound -nosplash -unattended -genesis -wwmannequin"
function Start-One([string]$Name, [string]$Map, [string]$Flags) {
    Remove-Item "$logs\coop-$Name.log" -ErrorAction SilentlyContinue
    Start-Process "$Engine\Engine\Binaries\Win64\UnrealEditor.exe" "`"$root\Wildworks.uproject`" $Map $small $Flags -saveddirsuffix=coop$Name -abslog=`"$logs\coop-$Name.log`"" -PassThru -WindowStyle Hidden
}
function Wait-For([string]$Name, [string]$Text, [datetime]$Until) {
    while ((Get-Date) -lt $Until) {
        if ((Test-Path "$logs\coop-$Name.log") -and (Select-String -Path "$logs\coop-$Name.log" -Pattern $Text -Quiet)) { return $true }
        Start-Sleep 2
    }
    $false
}
$end = (Get-Date).AddMinutes($Minutes); $own = @()
try {
    $own += Start-One 'host' '/Game/Maps/Island?game=/Script/Wildworks.WWGameMode?gxplay' '-gxskip -gxkit -gxcoopopen'
    if (-not (Wait-For 'host' 'GENESIS COOP open: 1' $end)) { 'the host did not open'; return }
    $own += Start-One 'guest' '/Game/Maps/AnimQA?game=/Script/Wildworks.WWGameMode' '-gxcoopjoin=127.0.0.1 -gxcoopplay'
    if (-not (Wait-For 'guest' 'GENESIS COOP played' $end)) { 'the guest did not get to the end' }
    Start-Sleep 7
}
finally { foreach ($p in $own) { if ($p -and -not $p.HasExited) { Stop-Process -Id $p.Id -Force } } }
foreach ($n in 'host', 'guest') {
    "== $n"
    Select-String -Path "$logs\coop-$n.log" -Pattern 'Fatal error|=== Critical error|Ensure condition failed|LogTemp: Error' | Select-Object -First 8 | ForEach-Object { '   ' + $_.Line }
    Select-String -Path "$logs\coop-$n.log" -Pattern "GENESIS COOP ${n}:" | Select-Object -Last 3 | ForEach-Object { '   ' + ($_.Line -replace '^\[[^\]]*\]\[[^\]]*\]', '').Trim() }
}
