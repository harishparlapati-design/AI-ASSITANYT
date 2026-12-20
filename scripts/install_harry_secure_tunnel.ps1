[CmdletBinding()]
param()
$ErrorActionPreference = 'Stop'
$ProjectRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$Runner = Join-Path $PSScriptRoot 'start_harry_secure_tunnel.ps1'
if (-not (Test-Path -LiteralPath $Runner)) { throw "Runner not found: $Runner" }
$HasPython = (Get-Command python -ErrorAction SilentlyContinue) -or (Test-Path -LiteralPath (Join-Path $ProjectRoot '.venv\Scripts\python.exe')) -or (Test-Path -LiteralPath (Join-Path $ProjectRoot 'venv\Scripts\python.exe'))
if (-not $HasPython) { throw 'Python 3.10+ or a project virtual environment is required.' }
if (-not (Get-Command cloudflared -ErrorAction SilentlyContinue)) { throw 'Install cloudflared and ensure it is on PATH before installing this task.' }
$SecretDir = Join-Path $env:LOCALAPPDATA 'Harry\secrets'
$TokenFile = Join-Path $SecretDir 'cloudflared-token'
New-Item -ItemType Directory -Force -Path $SecretDir | Out-Null
if (-not (Test-Path -LiteralPath $TokenFile)) { throw "First create your Cloudflare Tunnel and save its token to: $TokenFile" }
$identity = [System.Security.Principal.WindowsIdentity]::GetCurrent().Name
& icacls $SecretDir /inheritance:r /grant:r "$($identity):(OI)(CI)F" 'SYSTEM:(OI)(CI)F' | Out-Null
if ($LASTEXITCODE -ne 0) { throw 'Could not secure the Cloudflare token directory ACL.' }
& icacls $TokenFile /inheritance:r /grant:r "$($identity):F" 'SYSTEM:F' | Out-Null
if ($LASTEXITCODE -ne 0) { throw 'Could not secure the Cloudflare token file ACL.' }
$TaskName = 'HarryAI-SecureTunnel'
$Arguments = '-NoProfile -ExecutionPolicy Bypass -File "' + $Runner + '"'
$Action = New-ScheduledTaskAction -Execute 'powershell.exe' -Argument $Arguments -WorkingDirectory $ProjectRoot
$Trigger = New-ScheduledTaskTrigger -AtLogOn -User $env:USERNAME
$Settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit ([TimeSpan]::Zero) -RestartCount 999 -RestartInterval (New-TimeSpan -Minutes 1)
$Principal = New-ScheduledTaskPrincipal -UserId $env:USERNAME -LogonType Interactive -RunLevel Limited
Register-ScheduledTask -TaskName $TaskName -Action $Action -Trigger $Trigger -Settings $Settings -Principal $Principal -Description 'Runs local Harry UI and its outbound Cloudflare Tunnel.' -Force | Out-Null
Start-ScheduledTask -TaskName $TaskName
Write-Host "Installed and started $TaskName."
Write-Host "Logs: $env:LOCALAPPDATA\Harry\logs"
Write-Host 'Remove with: Unregister-ScheduledTask -TaskName HarryAI-SecureTunnel -Confirm:$false'