# Renders the saved shots one after another with play.py: no window, below normal priority, frames that are there are skipped.
# Stands aside while PAUSE.txt or MEASURE.txt lies in the film folder, while the game or any Steam game, the editor or a build runs, or while less than 30 GB are free on C:.
param([string]$Shots, [string]$Size = '1920x804', [int]$Samples = 64, [string]$Frames = '', [string]$Out = 'frames', [string]$Busy = 'Wildworks*,UnrealEditor*,UnrealBuildTool*,AutomationTool*,ShaderCompileWorker*,cod,cod2*,cod_*,codhq*,sp2*-cod,mp2*-cod', [int]$Stop = 0)
$film = Split-Path $PSScriptRoot -Parent; $log = "$film\$Out.log"; $end = if ($Stop) { (Get-Date).AddMinutes($Stop) } else { [datetime]::MaxValue }
(Get-Process -Id $PID).PriorityClass = 'BelowNormal'   # what it starts inherits this
$blender = 'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe'
$env:WWKINO = "$film\kino-src"
function Blocked {
    $steam = Get-ItemProperty 'HKCU:\Software\Valve\Steam' -ErrorAction SilentlyContinue; if ($steam -and $steam.RunningAppID) { return $true }   # any game started through Steam
    if ((Test-Path "$film\PAUSE.txt") -or (Test-Path "$film\MEASURE.txt")) { return $true }
    if (Get-Process -Name ($Busy -split ',') -ErrorAction SilentlyContinue | Where-Object { $_.ProcessName -ne 'WildworksLauncher' }) { return $true }
    return (Get-PSDrive C).Free -lt 30GB
}
New-Item -ItemType Directory -Force "$film\$Out" | Out-Null
foreach ($k in ($Shots -split ',')) {
    while ((Get-Date) -lt $end) {
        while ((Blocked) -and (Get-Date) -lt $end) { Start-Sleep 5 }
        if ((Get-Date) -ge $end) { break }
        $more = @(); if ($Frames) { $more = @('--frames', $Frames) }
        $what = if ($k -eq 'm17') { @("`"$PSScriptRoot\kino.py`"") } else { @("`"$PSScriptRoot\play.py`"") }   # the old man builds himself from kino-src, the others were saved
        $file = if ($k -eq 'm17') { @() } else { @("`"$film\shots\$k.blend`"") }
        $p = Start-Process $blender -WindowStyle Hidden -PassThru -RedirectStandardOutput "$log.$k.txt" -RedirectStandardError "$log.$k.err.txt" -ArgumentList (@('-b', '--factory-startup') + $file + @('--python-exit-code', '9', '--python') + $what + @('--', '--device', 'gpu', '--size', $Size, '--samples', $Samples, '--out', "`"$film\$Out\$k`"") + $more)
        $null = $p.Handle; $p.PriorityClass = 'BelowNormal'; $mine = $false; $cut = $false; $since = Get-Date
        while (-not $p.HasExited) { Start-Sleep 2; if (((Blocked) -or (Get-Date) -ge $end) -and -not $mine) { New-Item "$film\$Out\PAUSE.txt" -Force | Out-Null; $mine = $true; $since = Get-Date }   # play.py stops after its frame
            if ($mine -and -not $p.HasExited -and ((Get-Date) - $since).TotalSeconds -gt 45) { $p.Kill(); $null = $p.WaitForExit(20000); $cut = $true } }   # a frame that crawls because the game has the card is given up; a half frame is only a .part.png
        if ($mine) { Remove-Item "$film\$Out\PAUSE.txt" -ErrorAction SilentlyContinue }
        "$(Get-Date -f 'HH:mm:ss') $k exit $($p.ExitCode), $(@(Get-ChildItem "$film\$Out\$k" -Filter ????.png).Count) frames" | Tee-Object -FilePath $log -Append
        if ($p.ExitCode -ne 7 -and -not $cut) { break }
    }
}
