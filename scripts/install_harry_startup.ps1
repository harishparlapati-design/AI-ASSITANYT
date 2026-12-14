[CmdletBinding()]
param([switch]$Voice)
$ErrorActionPreference = 'Stop'
$ProjectRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$Runner = Join-Path $PSScriptRoot 'start_harry_24x7.ps1'
if (-not (Test-Path $Runner)) { throw "Harry startup runner not found: $Runner" }
if (-not (Get-Command python -ErrorAction SilentlyContinue)) { throw 'Python was not found on PATH. Configure Harry first.' }
$TaskName = 'HarryAI-24x7'
$Args = "-NoProfile -ExecutionPolicy Bypass -File `"$Runner`""
if ($Voice) { $Args += ' -Voice' }
$Action = New-ScheduledTaskAction -Execute 'powershell.exe' -Argument $Args -WorkingDirectory $ProjectRoot
$Trigger = New-ScheduledTaskTrigger -AtLogOn -User $env:USERNAME
$Settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit ([TimeSpan]::Zero) -RestartCount 999 -RestartInterval (New-TimeSpan -Minutes 1)
$Principal = New-ScheduledTaskPrincipal -UserId $env:USERNAME -LogonType Interactive -RunLevel Limited
Register-ScheduledTask -TaskName $TaskName -Action $Action -Trigger $Trigger -Settings $Settings -Principal $Principal -Description 'Starts Harry at user logon and keeps it running.' -Force | Out-Null
Start-ScheduledTask -TaskName $TaskName
Write-Host "Installed and started $TaskName. Logs: $env:LOCALAPPDATA\Harry\logs"
Write-Host "Remove with: Unregister-ScheduledTask -TaskName '$TaskName' -Confirm:`$false"
