# Two games on this PC, one the guest of the other, windowless: the host opens a world, the guest joins it, builds, fills and empties a chest, fells a tree,
# drops a thing and takes the chest down again. Both say every three seconds how their world stands; at the end the two last counts are set side by side.
#   powershell -ExecutionPolicy Bypass -File Tools\coop.ps1 [-Minutes 12] [-Picture] [-Line] [-Room]
# -Picture: with the free ground and the mannequin, for Saved_coopguest\Coop.png (the host as the guest sees them).
# -Line: not by address but by the code of our switchboard, which runs here for as long as this takes (Server\line.py).
# -Room: the way a player takes. The host opens a room on the title screen, the guest comes into it, and only then the host starts a new game; both load it (-Minutes 40).
param([string]$Engine = 'C:\Users\Cavidan\Epic Games\UE_5.9', [int]$Minutes = 12, [switch]$Picture, [switch]$Line, [switch]$Room)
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
$end = (Get-Date).AddMinutes($Minutes); $own = @(); $where = '127.0.0.1'; $way = ''
try {
    if ($Line) {
        $own += Start-Process "$Engine\Engine\Binaries\ThirdParty\Python3\Win64\python.exe" "`"$root\Server\line.py`" 8790 `"$logs\line.db`"" -PassThru -WindowStyle Hidden
        $way = '-gxline=ws://127.0.0.1:8790'
    }
    $own += if ($Room) { Start-One 'host' '/Game/Maps/AnimQA?game=/Script/Wildworks.WWGameMode' "-gxcooproom $way" }
        else { Start-One 'host' '/Game/Maps/Island?game=/Script/Wildworks.WWGameMode?gxplay' "-gxskip -gxkit -gxcoopopen $way" }
    if (-not (Wait-For 'host' 'GENESIS COOP open: 1' $end)) { 'the host did not open'; return }
    if ($Line) {
        if (-not (Wait-For 'host' 'WW line: our world is' $end)) { 'the switchboard gave no code'; return }
        $where = (Select-String -Path "$logs\coop-host.log" -Pattern 'our world is (\S+)').Matches[0].Groups[1].Value
    }
    $own += Start-One 'guest' '/Game/Maps/AnimQA?game=/Script/Wildworks.WWGameMode' "-gxcoopjoin=$where -gxcoopplay $way"
    if ($Room -and -not (Wait-For 'host' 'GENESIS COOP room: the friend is in it' $end)) { 'the guest did not get into the room'; return }
    if (-not (Wait-For 'guest' 'GENESIS COOP played' $end)) { 'the guest did not get to the end' }
    Start-Sleep 7
}
finally { foreach ($p in $own) { if ($p -and -not $p.HasExited) { Stop-Process -Id $p.Id -Force } } }
foreach ($n in 'host', 'guest') {
    "== $n"
    Select-String -Path "$logs\coop-$n.log" -Pattern 'Fatal error|=== Critical error|Ensure condition failed|LogTemp: Error' | Select-Object -First 8 | ForEach-Object { '   ' + $_.Line }
    Select-String -Path "$logs\coop-$n.log" -Pattern "GENESIS COOP ${n}:|GENESIS COOP room|GENESIS COOP beasts" | Select-Object -Last 8 | ForEach-Object { '   ' + ($_.Line -replace '^\[[^\]]*\]\[[^\]]*\]', '').Trim() }
}
