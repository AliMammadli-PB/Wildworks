# Plays the hidden walks (Tools\walks\*.txt) one after the other in the packaged game, windowless and at low priority, and says of each what did not hold. Development builds only.
#   powershell -ExecutionPolicy Bypass -File Tools\walks.ps1 -Exe <...\Wildworks.exe> [-Only walk,axe] [-Not domino,groups] [-Minutes 25] [-Keep]
# The start line of a walk stands in its head: "# Wildworks -genesis ... -gxhandfile=<this file>"; with several of them it is played once for each.
# Each begins without any save (Saved_walks), unless its head says "# keeps the save of <the walk before>" or -Keep is given.
# What came of it: Saved_walks is copied to <-Out>\<walk> (out.txt, the diary, the pictures), and one table to <-Out>\result.txt. Only the programs started here are ever stopped.
param([Parameter(Mandatory)][string]$Exe, [string[]]$Only = @(), [string[]]$Not = @(), [int]$Minutes = 25, [switch]$Keep, [string]$Out = '')
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot; $Exe = (Resolve-Path $Exe).Path
$Only = @($Only | ForEach-Object { $_ -split ',' }); $Not = @($Not | ForEach-Object { $_ -split ',' })   # with -File a list comes as one word
if (-not $Out) { $Out = Join-Path $root "Saved\walks\$(Get-Date -Format 'yyyyMMdd-HHmm')" }
New-Item -ItemType Directory -Force $Out | Out-Null
$name = 'walks'; $game = Split-Path (Split-Path (Split-Path $Exe)); $saved = Join-Path $game "Saved_$name"   # <package>\Wildworks\Binaries\Win64\Wildworks.exe
if (-not (Test-Path (Join-Path $game 'Content'))) { throw "$Exe is not the program inside a package" }
$all = Get-ChildItem "$PSScriptRoot\walks\*.txt" | Where-Object { (-not $Only.Count -or $Only -contains $_.BaseName) -and $Not -notcontains $_.BaseName } | Sort-Object { $_.BaseName -like 't-*' }, BaseName
$sum = @("exe $((Get-FileHash $Exe).Hash.Substring(0, 8)), $(Get-Date -Format 'yyyy-MM-dd HH:mm')")
foreach ($w in $all) {
    $head = Get-Content $w.FullName -Encoding UTF8 | Where-Object { $_ -like '#*' }
    $lines = @($head | Where-Object { $_ -like '# Wildworks *' }); $n = 0
    if (-not $lines.Count) { $sum += "$($w.BaseName)   NO START LINE"; continue }
    foreach ($line in $lines) {
    $n++; $called = $w.BaseName + $(if ($lines.Count -gt 1) { "-$n" })
    $flags = $line.Substring(12).Replace('<name>', $name).Replace('<this file>', "`"$($w.FullName)`"")
    if (-not $Keep -and -not ($head -like '# keeps the save of *') -and (Test-Path "$saved\SaveGames")) { Get-ChildItem "$saved\SaveGames" -File | Remove-Item -Force }
    if (Test-Path "$saved\Hand") { Get-ChildItem "$saved\Hand" -File | Remove-Item -Force }
    # Without a window nothing holds the processor back to the pace of the card: with no limit of frames the game stands .1 s about twice a second until the card has worked off what waits (traced 31 December), and every count of long frames is wrong.
    $ini = "$saved\Config\Windows\GameUserSettings.ini"
    if (Test-Path $ini) { [IO.File]::WriteAllText($ini, ([IO.File]::ReadAllText($ini) -replace '(?m)^FrameRateLimit=[^\r\n]*', 'FrameRateLimit=100.000000')) }
    if (-not (Test-Path $ini) -or -not (Select-String -Path $ini -Pattern '^FrameRateLimit=100' -Quiet)) { $sum += "$called   NO LIMIT OF FRAMES: its long frames prove nothing" }
    $t = Get-Date
    $p = Start-Process $Exe "$flags -unattended -nosplash" -PassThru -WindowStyle Hidden
    $null = $p.Handle   # or there is no exit code afterwards
    try { $p.PriorityClass = 'BelowNormal' } catch {}
    $late = -not $p.WaitForExit($Minutes * 60000)
    if ($late) { Stop-Process -Id $p.Id -Force; $p.WaitForExit() }
    $to = Join-Path $Out $called; New-Item -ItemType Directory -Force $to | Out-Null
    if (Test-Path "$saved\Hand") { Copy-Item "$saved\Hand\*" $to -Force }
    $diary = Get-ChildItem "$saved\Logs\Wildworks-*.txt" -ErrorAction SilentlyContinue | Where-Object { $_.LastWriteTime -ge $t } | Sort-Object LastWriteTime | Select-Object -Last 1
    $notes = @(); if ($diary) { Copy-Item $diary.FullName "$to\diary.txt" -Force; $notes = @(Get-Content $diary.FullName -Encoding UTF8) }
    $said = @(); if (Test-Path "$to\out.txt") { $said = @(Get-Content "$to\out.txt" -Encoding UTF8) }
    $end = @($notes) + $said | Where-Object { $_ -match 'HAND RESULT' } | Select-Object -Last 1   # a walk that ends with quit has its last line in the diary only
    $play = -1; for ($i = 0; $i -lt $notes.Count; $i++) { if ($notes[$i] -match 'IN PLAY') { $play = $i; break } }
    $long = @(if ($play -ge 0) { $notes[$play..($notes.Count - 1)] | Where-Object { $_ -match '\bLONG \d+ ms' } })
    $sum += "$called   $(if ($late) { "STOPPED after $Minutes minutes" } elseif ($end -match 'HAND RESULT ([^|]*)') { $Matches[1].Trim() } else { 'NOT FINISHED' }), exit $($p.ExitCode), $([int]((Get-Date) - $t).TotalSeconds) s, long frames in play: $($long.Count)"
    $about = ''
    foreach ($s in $said) {
        if ($s -match '^\d+ (#.*?) \|') { $about = $Matches[1] }
        elseif ($s -match '^\d+ (FAILED .*|.*\?\?.*)$') { $sum += "      $about  >  $s"; }
    }
    $long | Select-Object -First 6 | ForEach-Object { $sum += '      ' + $_.Substring(0, [Math]::Min(260, $_.Length)).Trim() }
    $notes | Where-Object { $_ -match 'STILL IN ONE FRAME|CRASH|SAVING FAILED|DOMINO \?\?|Chess: the engine' } | Select-Object -First 8 | ForEach-Object { $sum += '      ' + $_.Substring(0, [Math]::Min(300, $_.Length)).Trim() }
    $sum | Set-Content "$Out\result.txt" -Encoding UTF8
    }
}
$sum
