# Builds the editor's code and plays every rule test of the game on the island, windowless, one after the other. One line for each at the end.
#   powershell -ExecutionPolicy Bypass -File Tools\check.ps1                       all of it
#   ... -NoBuild -Only era,body                                                    just these, with the code as it is
#   ... -NoBuild -Only none -Shows hearth,footing,truck                            only pictures: Saved\Screenshots\show-<name>.png, free ground and the mannequin
# A test is over when its last line is in the log or its time is up; only the programs started here are ever stopped.
param([string]$Engine = 'C:\Users\Cavidan\Epic Games\UE_5.9', [switch]$NoBuild, [string[]]$Only = @(), [string[]]$Shows = @(), [int]$Shot = 35, [string]$Map = '/Game/Maps/Island')
$ErrorActionPreference = 'Stop'
$Only = @($Only | ForEach-Object { $_ -split ',' }); $Shows = @($Shows | ForEach-Object { $_ -split ',' })   # with -File a list comes as one word
$root = Split-Path $PSScriptRoot; $logs = Join-Path $root 'Saved\check'; New-Item -ItemType Directory -Force $logs | Out-Null
if (-not $NoBuild) {
    $ErrorActionPreference = 'Continue'   # a warning on the error stream is no reason to stop
    & "$Engine\Engine\Build\BatchFiles\Build.bat" WildworksEditor Win64 Development "-project=$root\Wildworks.uproject" -NoHotReload -WaitMutex *> "$logs\build.log"
    if ($LASTEXITCODE) { Select-String -Path "$logs\build.log" -Pattern 'error C\d+|error LNK|fatal error' | Select-Object -Unique -First 40 | ForEach-Object { $_.Line.Trim() }; Write-Output 'FAILED build'; exit 1 }
    $ErrorActionPreference = 'Stop'; Write-Output 'build ok'
}
function Play([string]$Name, [string]$Flags, [string]$Last, [int]$Minutes) {
    $log = "$logs\$Name.log"; Remove-Item $log -ErrorAction SilentlyContinue; $t = Get-Date
    $a = "`"$root\Wildworks.uproject`" $Map`?game=/Script/Wildworks.WWGameMode?gxplay -game -RenderOffscreen -ResX=1280 -ResY=720 -nosound -nosplash -unattended -genesis -gxtest -gxskip -gxkit $Flags -saveddirsuffix=check-$Name -abslog=`"$log`""
    $p = Start-Process "$Engine\Engine\Binaries\Win64\UnrealEditor.exe" $a -PassThru -WindowStyle Hidden
    while (-not $p.HasExited -and ((Get-Date) - $t).TotalMinutes -lt $Minutes) {
        Start-Sleep 3
        if ($Last -and (Test-Path $log) -and (Select-String -Path $log -Pattern $Last -Quiet)) { Start-Sleep 2; break }
    }
    if (-not $p.HasExited) { Stop-Process -Id $p.Id -Force }
    if (-not (Test-Path $log)) { return "$Name   NO LOG" }
    $bad = Select-String -Path $log -Pattern 'GENESIS[^:]*(FAIL|cannot)|Fatal error|=== Critical error|Ensure condition failed|LogTemp: Error(?! (test|with param|with context): UE::UnifiedErrorTest)' | ForEach-Object {   # those three the engine says at every start
        '   ' + ($_.Line -replace '^\[[^\]]*\]\[[^\]]*\]', '').Trim() } | Select-Object -Unique -First 25
    $end = if ($Last) { Select-String -Path $log -Pattern $Last | Select-Object -Last 1 | ForEach-Object { ($_.Line -replace '^\[[^\]]*\]\[[^\]]*\]', '').Trim() } } else { 'picture' }
    "$Name   $(if ($bad) { 'FAULTS BELOW, ' })$(if ($end) { $end } else { 'NOT FINISHED' })   $([int]((Get-Date) - $t).TotalSeconds) s"; $bad
}
$tests = @(
    @('rules', '', 'GENESIS TEST (PASS|FAIL)', 6), @('era', '-gxeratest', 'GENESIS ERA TEST (PASS|FAIL)', 15),
    @('camp', '-gxcamptest', 'GENESIS CAMP TEST (PASS|FAIL)', 10), @('body', '-gxbodytest', 'GENESIS BODY TEST (PASS|FAIL)', 20),
    @('trees', '-gxtreetest -wwmannequin', 'GENESIS TREE TEST (PASS|FAIL)', 20),
    @('swim', '-gxswimtest', 'GENESIS SWIM TEST (PASS|FAIL)', 25), @('ground', '-gxgroundtest', 'GENESIS GROUND TEST (PASS|FAIL)', 15),
    @('coop', '-gxcooptest', 'GENESIS COOP TEST (PASS|FAIL)', 8))
$sum = @(foreach ($s in $tests) { if (-not $Only.Count -or $Only -contains $s[0]) { Play $s[0] $s[1] $s[2] $s[3] } })
$sum += @(foreach ($s in $Shows) { Play "show-$s" "-gxshow=$s -wwmannequin -wwshot=$Shot -wwshotname=show-$s" '' 8 })
Write-Output '' '== what came out'; $sum
$known = @($tests | ForEach-Object { $_[0] }) + 'none'; $odd = @($Only | Where-Object { $known -notcontains $_ })
if ($odd) { Write-Output "FAILED no test called $($odd -join ', ')"; exit 1 }
if ($sum | Where-Object { $_ -match 'FAULTS BELOW|NOT FINISHED|NO LOG|TEST FAIL' }) { Write-Output 'FAILED'; exit 1 }
exit 0
