[CmdletBinding()]
param(
    [string]$TokenFile = (Join-Path $env:LOCALAPPDATA 'Harry\secrets\cloudflared-token'),
    [int]$Port = 8765
)
$ErrorActionPreference = 'Stop'
$ProjectRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$LogDir = Join-Path $env:LOCALAPPDATA 'Harry\logs'
New-Item -ItemType Directory -Force -Path $LogDir | Out-Null
$HarryOut = Join-Path $LogDir 'tunnel-harry.out.log'
$HarryErr = Join-Path $LogDir 'tunnel-harry.err.log'
$TunnelOut = Join-Path $LogDir 'cloudflared.out.log'
$TunnelErr = Join-Path $LogDir 'cloudflared.err.log'

$PythonCmd = Get-Command python -ErrorAction SilentlyContinue
$VenvPython = Join-Path $ProjectRoot '.venv\Scripts\python.exe'
$LegacyVenvPython = Join-Path $ProjectRoot 'venv\Scripts\python.exe'
if (Test-Path -LiteralPath $VenvPython) { $PythonExe = $VenvPython }
elseif (Test-Path -LiteralPath $LegacyVenvPython) { $PythonExe = $LegacyVenvPython }
elseif ($PythonCmd) { $PythonExe = $PythonCmd.Source }
else { throw 'Python is missing from PATH and no project virtual environment was found. Configure Harry first.' }
$CloudflaredCmd = Get-Command cloudflared -ErrorAction SilentlyContinue
if (-not $CloudflaredCmd) { throw 'cloudflared is missing from PATH. Install Cloudflare Tunnel first.' }
$versionText = (& $CloudflaredCmd.Source version 2>&1 | Out-String)
if ($versionText -notmatch 'cloudflared version (\d+\.\d+\.\d+)') { throw "Could not determine cloudflared version: $versionText" }
if ([version]$Matches[1] -lt [version]'2025.4.0') { throw "cloudflared 2025.4.0 or later is required for --token-file. Found $($Matches[1])." }
if (-not (Test-Path -LiteralPath $TokenFile -PathType Leaf)) {
    throw "Tunnel token file missing: $TokenFile. Create a remotely-managed Cloudflare Tunnel and save its token in this file."
}
$token = (Get-Content -LiteralPath $TokenFile -Raw).Trim()
if (-not $token) { throw 'Cloudflare tunnel token file is empty.' }
$token = $null

function Test-HarryPort {
    $client = [System.Net.Sockets.TcpClient]::new()
    try {
        $result = $client.BeginConnect('127.0.0.1', $Port, $null, $null)
        $ok = $result.AsyncWaitHandle.WaitOne(700)
        if (-not $ok) { return $false }
        $client.EndConnect($result)
        return $true
    } catch { return $false }
    finally { $client.Dispose() }
}

$Harry = $null
$Tunnel = $null
try {
    while ($true) {
        if (-not (Test-HarryPort)) {
            if ($Harry -and -not $Harry.HasExited) {
                Start-Sleep -Seconds 2
            } else {
                "[$(Get-Date -Format o)] Starting Harry UI on its configured loopback address." | Add-Content $HarryOut
                $Harry = Start-Process -FilePath $PythonExe -ArgumentList @('main.py','--ui') -WorkingDirectory $ProjectRoot -PassThru -WindowStyle Hidden -RedirectStandardOutput $HarryOut -RedirectStandardError $HarryErr
            }
        }

        if (-not $Tunnel -or $Tunnel.HasExited) {
            "[$(Get-Date -Format o)] Starting Cloudflare Tunnel (token value is never logged)." | Add-Content $TunnelOut
            $Tunnel = Start-Process -FilePath $CloudflaredCmd.Source -ArgumentList @('tunnel','--no-autoupdate','run','--token-file',$TokenFile) -PassThru -WindowStyle Hidden -RedirectStandardOutput $TunnelOut -RedirectStandardError $TunnelErr
        }
        Start-Sleep -Seconds 5
    }
}
finally {
    if ($Tunnel -and -not $Tunnel.HasExited) { Stop-Process -Id $Tunnel.Id -Force -ErrorAction SilentlyContinue }
    if ($Harry -and -not $Harry.HasExited) { Stop-Process -Id $Harry.Id -Force -ErrorAction SilentlyContinue }
}