# Makes everything the island version needs inside the editor, in the order the scripts ask for, one hidden editor after another.
#   powershell -ExecutionPolicy Bypass -File Tools\make_world.ps1                  all of it
#   ... -Since <commit>          found_import, animals_import, real_import and audio_import bring in only what of Art has changed since then
#   ... -From island_ground      goes on from that step        ... -Only machines_import,genesis_catalog      just these
# It stops at the first step that fails. Logs: Saved\make_world\<step>.log; what matters of them is printed.
param([string]$Engine = "$env:USERPROFILE\Epic Games\UE_5.9", [string]$From = '', [string[]]$Only = @(), [int]$Minutes = 60, [string]$Since = '')
$ErrorActionPreference = 'Stop'
$Only = @($Only | ForEach-Object { $_ -split ',' })   # with -File a list comes as one word
$root = Split-Path $PSScriptRoot; $logs = Join-Path $root 'Saved\make_world'; New-Item -ItemType Directory -Force $logs | Out-Null
$editor = Join-Path $Engine 'Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
# name, more arguments. py: plain Python (numpy, scipy, pillow), no editor.
$steps = @(
    @('py:island_make', ''), @('py:island_surfaces', ''),
    @('ui_import', ''), @('interface_import', ''), @('factory_import', '-wwfield'), @('machines_import', ''), @('people_import', ''), @('mate_steps', ''), @('found_import', ''), @('found_skins', ''), @('rubble_import', ''), @('detail_import', ''), @('leaf_skins', ''), @('limb_import', ''), @('works_import', ''), @('tool_sockets', ''), @('fir_bark', '-wwfoot'), @('roots_import', ''), @('vale_stream', '-wwlook'), @('animals_import', ''), @('lighter', ''),
    @('real_import', ''), @('audio_import', ''), @('map_import', ''), @('rain_fx', ''), @('air_fx', ''), @('heat', ''), @('genesis_catalog', ''),
    @('island_ground', ''), @('plains_ground', '-wwisland'), @('ground_hole', ''), @('detail_import', ''), @('island_water', ''), @('under_fx', ''), @('stone', ''), @('film_import', ''), @('trunk_twins', ''), @('tree_sockets', ''), @('notch_fx', ''), @('island_build', ''))
$on = $From -eq ''
foreach ($s in $steps) {
    $name = $s[0] -replace '^py:', ''
    if ($name -eq $From) { $on = $true }
    if (-not $on -or ($Only.Count -and $Only -notcontains $name)) { continue }
    $log = Join-Path $logs "$name.log"; $script = "$root\Tools\$name.py" -replace '\\', '/'; $t = Get-Date
    Write-Output "== $name $($t.ToString('HH:mm:ss'))"
    if ($s[0] -like 'py:*') {
        $old = $ErrorActionPreference; $ErrorActionPreference = 'Continue'; & python $script *> $log; $code = $LASTEXITCODE; $ErrorActionPreference = $old
        Get-Content $log -Tail 6
        if ($code) { Write-Output "FAILED $name, exit $code"; exit 1 }
    } else {
        if ($name -in 'found_import', 'works_import', 'factory_import') { & python "$root\Tools\stale.py" --drop --step $name; if ($LASTEXITCODE) { Write-Output "FAILED stale before $name"; exit 1 } }   # a changed model would keep its old pictures
        $a = "`"$root\Wildworks.uproject`" /Engine/Maps/Entry -ExecutePythonScript=`"$script`" -unattended -RenderOffscreen -nosound -nosplash -abslog=`"$log`" $($s[1])$(if ($Since) { " -wwsince=$Since" })"
        $p = Start-Process $editor $a -PassThru -WindowStyle Hidden
        if (-not $p.WaitForExit($Minutes * 60000)) { $p.Kill(); Write-Output "FAILED $name, more than $Minutes minutes"; exit 1 }
        $text = Get-Content $log
        $text | Select-String 'LogPython: (Warning|Error|Display).*WW|LogPython: Error' | Select-Object -Last 45 | ForEach-Object { $_.Line -replace '^\[[^\]]*\]\[[^\]]*\]', '' }
        if ($text | Select-String -Quiet 'LogPython: Error|Fatal error|=== Critical error') { Write-Output "FAILED $name, see $log"; exit 1 }
    }
    Write-Output "   done in $([int]((Get-Date) - $t).TotalSeconds) s"
}
Write-Output 'ALL DONE'
