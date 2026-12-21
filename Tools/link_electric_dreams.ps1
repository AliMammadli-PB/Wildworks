# Brings Epic's "Electric Dreams Env" sample (Fab, 56 GB) into this project without copying it:
#   powershell -ExecutionPolicy Bypass -File Tools\link_electric_dreams.ps1 [-ED <path to ElectricDreamsEnv>]
# Content folders become directory junctions (files inside the three folders both projects have become hard links),
# the sample's shader/mesh cache is hard-linked, and its C++ module and three plugins are copied (they are small).
# Nothing in the sample's own folder is changed. Everything this script adds is listed in .gitignore, so the repo
# stays small: on a new PC, download the sample from Fab for UE 5.9 and run this once before building.
# Both folders must be on the same drive (hard links cannot cross drives).
param([string]$ED = "$env:USERPROFILE\Documents\Unreal Projects\ElectricDreamsEnv")
$ErrorActionPreference = "Stop"
$WW = Split-Path $PSScriptRoot -Parent
if (-not (Test-Path "$ED\ElectricDreamsEnv.uproject")) { throw "Electric Dreams not found at $ED" }
$ignored = New-Object System.Collections.Generic.List[string]
$made = 0

function Link-Item($from, $to, $rel) {
	$script:ignored.Add($rel)
	if (Test-Path -LiteralPath $to) { return }
	if ((Get-Item -LiteralPath $from).PSIsContainer) { New-Item -ItemType Junction -Path $to -Target $from | Out-Null }
	else { New-Item -ItemType HardLink -Path $to -Target $from | Out-Null }
	$script:made++
}

foreach ($top in Get-ChildItem -LiteralPath "$ED\Content" -Force) {
	$to = "$WW\Content\$($top.Name)"
	$ours = (Test-Path -LiteralPath $to) -and -not ((Get-Item -LiteralPath $to -Force).Attributes -band [IO.FileAttributes]::ReparsePoint)
	if (-not $ours) { Link-Item $top.FullName $to "/Content/$($top.Name)"; continue }
	foreach ($child in Get-ChildItem -LiteralPath $top.FullName -Force) {   # a folder this project has too: link what is inside
		$inside = "$to\$($child.Name)"
		$linked = (Test-Path -LiteralPath $inside) -and (((Get-Item -LiteralPath $inside -Force).Attributes -band [IO.FileAttributes]::ReparsePoint) -or ((Get-Item -LiteralPath $inside -Force).LinkType -eq "HardLink"))
		if ((Test-Path -LiteralPath $inside) -and -not $linked) { throw "Both projects have Content\$($top.Name)\$($child.Name)" }
		Link-Item $child.FullName $inside "/Content/$($top.Name)/$($child.Name)"
	}
}

New-Item -ItemType Directory -Force "$WW\DerivedDataCache" | Out-Null
if (Test-Path "$ED\DerivedDataCache\Compressed.ddp") { Link-Item "$ED\DerivedDataCache\Compressed.ddp" "$WW\DerivedDataCache\Compressed.ddp" "/DerivedDataCache" }

# Code: the sample's module and plugins, without their compiled binaries (the build makes them again).
robocopy "$ED\Source\ElectricDreamsSample" "$WW\Source\ElectricDreamsSample" /E /NFL /NDL /NJH /NJS | Out-Null
$ignored.Add("/Source/ElectricDreamsSample")
foreach ($plugin in Get-ChildItem "$ED\Plugins" -Directory) {
	robocopy $plugin.FullName "$WW\Plugins\$($plugin.Name)" /E /XD Binaries Intermediate /NFL /NDL /NJH /NJS | Out-Null
	$ignored.Add("/Plugins/$($plugin.Name)")
}
foreach ($config in "DefaultGameplayTags.ini") { Copy-Item "$ED\Config\$config" "$WW\Config\$config" -Force; $ignored.Add("/Config/$config") }

# .gitignore: replace the block this script owns.
$mark = "# --- Electric Dreams, linked by Tools/link_electric_dreams.ps1 (do not edit below) ---"
$text = (Get-Content "$WW\.gitignore" -Raw) -replace "(?s)\r?\n?$([regex]::Escape($mark)).*$", ""
$text = $text.TrimEnd() + "`n" + $mark + "`n" + (($ignored | Sort-Object -Unique) -join "`n") + "`n"
[IO.File]::WriteAllText("$WW\.gitignore", $text, (New-Object Text.UTF8Encoding $false))
"linked $made new items from $ED; $($ignored.Count) paths ignored by git"
