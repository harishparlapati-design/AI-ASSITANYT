[CmdletBinding()]
param([switch]$Voice)
$ErrorActionPreference = 'Stop'
$ProjectRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$LogDir = Join-Path $env:LOCALAPPDATA 'Harry\logs'
New-Item -ItemType Directory -Force -Path $LogDir | Out-Null
$Stdout = Join-Path $LogDir 'startup.out.log'
$Stderr = Join-Path $LogDir 'startup.err.log'
$Python = (Get-Command python -ErrorAction Stop).Source
$Arguments = @('main.py', '--ui')
if ($Voice) { $Arguments += '--voice' }
Set-Location $ProjectRoot
while ($true) {
    "[$(Get-Date)] Starting Harry from $ProjectRoot" | Add-Content $Stdout
    try {
        $Process = Start-Process -FilePath $Python -ArgumentList $Arguments -WorkingDirectory $ProjectRoot -Wait -PassThru -RedirectStandardOutput $Stdout -RedirectStandardError $Stderr
        "[$(Get-Date)] Harry exited with code $($Process.ExitCode)." | Add-Content $Stderr
    } catch { "[$(Get-Date)] Harry launch failed: $($_.Exception.Message)" | Add-Content $Stderr }
    Start-Sleep -Seconds 15
}
