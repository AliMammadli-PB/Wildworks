# Measures what the picture costs, and takes it: every place x every set of settings, one hidden run each, 1920x1080. Nothing is saved.
#   powershell -ExecutionPolicy Bypass -File Tools\look.ps1 -Name before                          all places as a strong card draws them
#   ... -Name cost -Places wood,camp -Sets old,high,epic,epic125,epic150                           what the pixels cost
#   ... -Name tries -Places wood,camp -Sets epic,px1,fog,shadow,gi,far,aniso,soft                  one change at a time, against epic
#   ... -Name wood4k -Places wood -Base dlss -X 3840 -Y 2160 -Sets dlss,gi2,refl2,shade2,post2,effect2,swrt,rtnear,shadowlod,nowind,px2,noplants,rays,nopost,notwigs     what a frame of the thick wood is made of
#   ... the same with -Profile and -Sets dlss,native,nopost   what each pass of the card costs: under the table, and whole in Saved\look\<name>-<place>-<set>.log
#   ... -Name big -Places wood,camp -Sets epic,dlaa,dlss -X 3840 -Y 2160                         on a 4K screen, as Ali plays
#   ... -Name base -Places factory -Factory 300 -Base dlss -X 3840 -Y 2160 -Sets dlss,noshadow,nolumen   in the middle of 300 running machines
#   ... -Name walk -Places wood,camp -Base dlss -X 3840 -Y 2160 -Sets dlss -Stroll   walking, for the stops: low is the slowest hundredth of the frames, worst the one slowest (ms)
#   ... -Name rain -Places stream,camp -Base dlaa -X 3840 -Y 2160 -Sets dlaa,dlss,notrans,nodecals,nowater,nomist -Rain   what rain costs: run it once more without -Rain
#   ... -Name night -Places camp,peak -Hour 22        -Turn 0,90,180,270 looks round to choose a direction
# Pictures: Saved_look\Screenshots\<name>-<place>-<set>.png, the table: Saved\look\<name>.csv. The vale's own ground, the hands and the figure are shown to no AI:
# pictures to be looked at come from the free ground (plains_ground.py -wwground=cc0 -wwgroundonly) or from places outside the vale; the figure is the mannequin here.
param([Parameter(Mandatory)][string]$Name, [string[]]$Places = @(), [string[]]$Sets = @('epic'), [double]$Hour = 12, [int[]]$Turn = @(), [int]$Shot = 40, [string]$More = '', [string]$Base = 'epic',
    [int]$X = 1920, [int]$Y = 1080, [string]$Engine = "$env:USERPROFILE\Epic Games\UE_5.9", [string]$Map = '/Game/Maps/Island', [switch]$Profile, [int]$Factory = 0, [switch]$Stroll, [switch]$Rain, [switch]$Lamps)
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot; $out = Join-Path $root 'Saved\look'; New-Item -ItemType Directory -Force $out | Out-Null
# metres, and the direction looked in (yaw, pitch). The list of test\qrafika-noqteleri.md in the project's files.
$at = [ordered]@{ landing = 92, 98, 0, -4; stream = 101, 122, 0, -10; camp = 60, 120, 0, -4; lakehouse = -700, -480, 0, -4; wreck = -980, 394, 0, -4; fen = -610, 790, 0, -4
    arch = 1290, 480, 0, 0; ice = -330, -780, 0, -4; peak = 116, -942, 0, -8; wood = 184, 978, 0, 2
    seadown = -1011.5, 304, 195, -35; lakedown = -744, -685.8, 119, -35   # at the edge, looking out: 40 cm deep three metres on, 90 at five, 180 at eight (reckoned from the heights of island_make.py)
    factory = 101, 118, 90, -6 }   # between two rows of the base that -Factory builds beside the camp
$set = @{ old = '-wwpreset=2 -wwscale=67'; high = '-wwpreset=2 -wwscale=100'; epic = '-wwpreset=3 -wwscale=100'; epic125 = '-wwpreset=3 -wwscale=125'; epic150 = '-wwpreset=3 -wwscale=150'
    dlaa = '-wwpreset=3 -wwdlss=1'; dlss = '-wwpreset=3 -wwdlss=2'; hold = '-wwpreset=3 -wwdlss=2 -wwhold=60'; holdall = '-wwpreset=3 -wwdlss=1 -wwhold=45'   # the last two: as it is played, DLSS goes down a mode where the card falls behind
    native = '-wwpreset=3 -wwscale=100' }
$try = @{ px1 = 'r.Nanite.MaxPixelsPerEdge 1'; fog = 'r.VolumetricFog.GridPixelSize 8,r.VolumetricFog.GridSizeZ 128'
    shadow = 'r.Shadow.Virtual.MaxPhysicalPages 8192,r.Shadow.Virtual.ResolutionLodBiasDirectional -0.5,r.Shadow.Virtual.ResolutionLodBiasDirectionalMoving -0.5'
    gi = 'sg.GlobalIlluminationQuality 4'; reflect = 'sg.ReflectionQuality 4'; far = 'r.ViewDistanceScale 1.5,grass.CullDistanceScale 1.5'; aniso = 'r.MaxAnisotropy 16,r.VT.MaxAnisotropy 16'
    soft = 'r.TSR.History.ScreenPercentage 200'
    swrt = 'r.Lumen.HardwareRayTracing 0'; rtnear = 'r.RayTracing.Culling.Radius 5000'; shadowlod = 'r.Shadow.Virtual.ResolutionLodBiasDirectional 1,r.Shadow.Virtual.ResolutionLodBiasDirectionalMoving 1'
    nowind = 'r.Nanite.AllowWPOMaterials 0'; px2 = 'r.Nanite.MaxPixelsPerEdge 2.5'; nofog = 'r.VolumetricFog 0'; noplants = 'ShowFlag.InstancedStaticMeshes 0,ShowFlag.InstancedFoliage 0'; nograss = 'ShowFlag.InstancedGrass 0'
    gi2 = 'sg.GlobalIlluminationQuality 2'; refl2 = 'sg.ReflectionQuality 2'; shade2 = 'sg.ShadowQuality 2'; post2 = 'sg.PostProcessQuality 2'; effect2 = 'sg.EffectsQuality 2' # one system a step down
    nopost = 'r.MotionBlurQuality 0,r.BloomQuality 0,r.DepthOfFieldQuality 0,r.LensFlareQuality 0,r.Tonemapper.Sharpen 0'
    px125 = 'r.Nanite.MaxPixelsPerEdge 1.25'; px15 = 'r.Nanite.MaxPixelsPerEdge 1.5'; near80 = 'r.ViewDistanceScale 0.8'; clouds0 = 'r.VolumetricCloud 0'; noshadow = 'ShowFlag.DynamicShadows 0'; nolumen = 'r.DynamicGlobalIlluminationMethod 0,r.ReflectionMethod 0'   # what a part costs, not what to ship
    notrans = 'ShowFlag.Translucency 0'; nodecals = 'ShowFlag.Decals 0'; nowater = 'ShowFlag.SingleLayerWater 0'; nomist = 'r.LocalFogVolume 0'   # the veil of rain; the wet skin on things; the stream; the mist over it
    rays0 = 'r.RayTracing.Geometry.InstancedStaticMeshes 0' }
if ($Factory) { $More += " -gxbig=$Factory$(if ($Lamps) { ' -gxlamps' })" }   # -Lamps: a burning lamp in every aisle of it, for -Hour 22
if ($Stroll) { $More += ' -wwstroll -wwsample=25'; $Shot = [Math]::Max($Shot, 60) }
if ($Rain) { $More += ' -gxweather'; $Shot = [Math]::Max($Shot, 80) }   # it pours from the start; the ground needs most of a minute to be wet through
if ($Profile) { $More += ' -wwexec=ProfileGPU' }
$set.notwigs = "$($set[$Base]) -gxnotwigs"
$set.nomega = "$($set[$Base]) -wwnomega"      # lamps as in 0.9.2: the nearest six with shadow maps, the rest without
$set.nostones = "$($set[$Base]) -wwnostones"  # the pebbles and rubble of the ground as a picture alone
$set.rays = "$($set[$Base]) -wwplantrays"   # the low cover back in the ray traced scene, as it was in 0.9.0
if (-not $Places.Count) { $Places = @($at.Keys) }
$Places = @($Places -split ','); $Sets = @($Sets -split ',')   # -File hands a list over as one word
$rows = foreach ($p in $Places) { foreach ($s in $Sets) { foreach ($t in $(if ($Turn.Count) { $Turn } else { $at[$p][2] })) {
    if (-not $at.Contains($p) -or -not ($set.ContainsKey($s) -or $try.ContainsKey($s))) { throw "no place or set called $p / $s" }
    $id = "$Name-$p-$s$(if ($Turn.Count) { "-$t" })"; $log = "$out\$id.log"; Remove-Item $log -ErrorAction SilentlyContinue
    Remove-Item (Join-Path $root 'Saved_look\SaveGames') -Recurse -Force -ErrorAction SilentlyContinue   # every run is a new game; the player's own saves lie elsewhere
    $flags = if ($set.ContainsKey($s)) { $set[$s] } else { "$($set[$Base]) -ExecCmds=`"$($try[$s])`"" }
    $a = "`"$root\Wildworks.uproject`" $Map`?game=/Script/Wildworks.WWGameMode?gxplay -game -RenderOffscreen -ResX=$X -ResY=$Y -ForceRes -nosound -nosplash -unattended -genesis -gxskip -wwmannequin -wwhour=$Hour -wwat=$($at[$p][0] * 100),$($at[$p][1] * 100),$t,$($at[$p][3]) $flags -wwshot=$Shot -wwshotname=$id -saveddirsuffix=look -abslog=`"$log`" $More"
    $run = Start-Process "$Engine\Engine\Binaries\Win64\UnrealEditor.exe" $a -PassThru -WindowStyle Hidden
    $until = (Get-Date).AddSeconds(480); $vram = 0   # the card's memory this run holds at most, asked by class name since the counters' own names are translated
    while (-not $run.WaitForExit(10000)) {
        if ((Get-Date) -gt $until) { Stop-Process -Id $run.Id -Force; break }
        if ($Stroll) { continue }   # the asking itself could be the stop that is looked for
        $held = (Get-CimInstance Win32_PerfFormattedData_GPUPerformanceCounters_GPUProcessMemory -ErrorAction SilentlyContinue | Where-Object Name -like "pid_$($run.Id)_*" | Measure-Object DedicatedUsage -Sum).Sum
        if ($held -gt $vram) { $vram = $held }
    }
    $text = if (Test-Path $log) { Get-Content $log -Raw } else { '' }
    $take = { param($Pattern) if ($text -match $Pattern) { $Matches[1] } else { '' } }
    [pscustomobject]@{ place = $p; set = $s; turn = $t; fps = & $take 'WW average FPS ([\d.]+)'; low = & $take 'WW slowest frames: low ([\d.]+)'; worst = & $take 'WW slowest frames: .*?worst ([\d.]+)'; stops = & $take 'WW slowest frames: .*?stops (\d+)'; gpu = & $take 'WW frame ms: .*?gpu ([\d.]+)'; game = & $take 'WW frame ms: game ([\d.]+)'
        render = & $take 'WW frame ms: .*?render ([\d.]+)'; vram = $(if ($vram) { [Math]::Round($vram / 1GB, 1) } else { '' }); drawn = & $take 'WW drawn (\S+ at \d+ %)'; compiling = & $take ', (\d+) shaders still compiling'; streamed = & $take 'streaming textures (\d+ MB of pool \d+ MB)' }
} } }
if ($Profile) { foreach ($r in $rows) { "$($r.place) $($r.set)"; & python "$PSScriptRoot\gpu_profile.py" "$out\$Name-$($r.place)-$($r.set)$(if ($Turn.Count) { "-$($r.turn)" }).log" 24 } }
$rows | Export-Csv "$out\$Name.csv" -NoTypeInformation; $rows | Format-Table -AutoSize | Out-String -Width 200
