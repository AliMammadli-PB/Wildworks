$ErrorActionPreference = 'Stop'
$exe = (Resolve-Path Tools/launcher/WildworksLauncher.exe).Path
$dir = "$env:ProgramFiles\Wildworks"
$script:bad = 0
function Check($what, $ok) { if (-not $ok) { $script:bad++ }; "$(if ($ok) {'ok  '} else {'FAIL'}) $what" }
$pw = ConvertTo-SecureString 'Pl4yer!x9Test' -AsPlainText -Force
New-LocalUser player -Password $pw | Out-Null; Add-LocalGroupMember Users player
New-LocalUser other -Password $pw | Out-Null; Add-LocalGroupMember Users other
$sid = (Get-LocalUser player).SID.Value
function As($user, $line) {
	$c = New-Object System.Management.Automation.PSCredential("$env:COMPUTERNAME\$user", $pw)
	$q = Start-Process cmd.exe -ArgumentList "/c $line" -Credential $c -WorkingDirectory C:\ -Wait -PassThru -WindowStyle Hidden
	"$user : exit $($q.ExitCode)" | Out-Host
}
function Make($d) { (Start-Process $exe -ArgumentList '--make-folder', "`"$d`"", $sid -Wait -PassThru).ExitCode }
Check 'makes the folder' ((Make $dir) -eq 0 -and (Test-Path $dir))
(icacls $dir) | Out-Host
As player "mkdir `"$dir\a b`" & echo 1 > `"$dir\a b\x.txt`""
Check 'the player can write there' (Test-Path "$dir\a b\x.txt")
As other "echo 1 > `"$dir\y.txt`""
Check 'another player cannot' (-not (Test-Path "$dir\y.txt"))
Check 'refuses a folder with strange things in it' ((Make $dir) -eq 2)
Check 'refuses a folder of another name' ((Make "$env:ProgramFiles\Common Files") -eq 1)
As player "rd /s /q `"$dir`""
Check 'the player can remove the game without rights' (-not (Test-Path $dir))
$p = Start-Process $exe -PassThru -WorkingDirectory $env:TEMP -Environment @{ WW_UPDATE_URL = 'http://127.0.0.1:9' } -ArgumentList '--install'
Start-Sleep 12; if (-not $p.HasExited) { $p.Kill() }
Check 'the setup goes to Program Files by itself' (Test-Path "$dir\WildworksLauncher.exe")
Check 'Installed apps names it' ((Get-ItemProperty 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\Wildworks').InstallLocation -eq $dir)
Check 'in the Start menu' (Test-Path "$env:APPDATA\Microsoft\Windows\Start Menu\Programs\Wildworks.lnk")
if ($script:bad) { exit 1 }
