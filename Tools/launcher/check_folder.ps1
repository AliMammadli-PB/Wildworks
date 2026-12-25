$ErrorActionPreference = 'Stop'
$exe = (Resolve-Path Tools/launcher/WildworksLauncher.exe).Path
$dir = "$env:ProgramFiles\Wildworks"
$script:bad = 0
function Check($what, $ok) { if (-not $ok) { $script:bad++ }; "$(if ($ok) {'ok  '} else {'FAIL'}) $what" }
$pw = ConvertTo-SecureString 'Pl4yer!x9Test' -AsPlainText -Force
New-LocalUser player -Password $pw | Out-Null; Add-LocalGroupMember Users player
New-LocalUser other -Password $pw | Out-Null; Add-LocalGroupMember Users other
$sid = (Get-LocalUser player).SID.Value
function As($user, $line) {   # runs a cmd line as an ordinary user, by a scheduled task
	schtasks /create /tn t /tr "cmd /c $line" /sc once /st 23:59 /ru $user /rp 'Pl4yer!x9Test' /f | Out-Null
	schtasks /run /tn t | Out-Null; Start-Sleep 1
	while ((schtasks /query /tn t /fo csv | ConvertFrom-Csv).Status -eq 'Running') { Start-Sleep 1 }
	schtasks /delete /tn t /f | Out-Null
}
secedit /export /cfg s.inf /areas USER_RIGHTS | Out-Null   # batch logon for the two test users
$o = (Get-LocalUser other).SID.Value
(Get-Content s.inf) -replace '^(SeBatchLogonRight = .*)$', "`$1,*$sid,*$o" | Set-Content s.inf -Encoding unicode
secedit /configure /db s.sdb /cfg s.inf /areas USER_RIGHTS | Out-Null
function Make($d) { (Start-Process $exe -ArgumentList '--make-folder', "`"$d`"", $sid -Wait -PassThru).ExitCode }
Check 'makes the folder' ((Make $dir) -eq 0 -and (Test-Path $dir))
(icacls $dir) | Out-Host
As player "mkdir `"`"$dir\a b`"`" & echo 1 > `"`"$dir\a b\x.txt`"`""
Check 'the player can write there' (Test-Path "$dir\a b\x.txt")
As other "echo 1 > `"`"$dir\y.txt`"`""
Check 'another player cannot' (-not (Test-Path "$dir\y.txt"))
Check 'refuses a folder with strange things in it' ((Make $dir) -eq 2)
Check 'refuses a folder of another name' ((Make "$env:ProgramFiles\Common Files") -eq 1)
As player "rd /s /q `"`"$dir`"`""
Check 'the player can remove the game without rights' (-not (Test-Path $dir))
$p = Start-Process $exe -PassThru -WorkingDirectory $env:TEMP -Environment @{ WW_UPDATE_URL = 'http://127.0.0.1:9' } -ArgumentList '--install'
Start-Sleep 12; if (-not $p.HasExited) { $p.Kill() }
Check 'the setup goes to Program Files by itself' (Test-Path "$dir\WildworksLauncher.exe")
Check 'Installed apps names it' ((Get-ItemProperty 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\Wildworks').InstallLocation -eq $dir)
Check 'in the Start menu' (Test-Path "$env:APPDATA\Microsoft\Windows\Start Menu\Programs\Wildworks.lnk")
if ($script:bad) { exit 1 }
