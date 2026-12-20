$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$paths = @(
    (Join-Path $root 'scripts\start_harry_secure_tunnel.ps1'),
    (Join-Path $root 'scripts\install_harry_secure_tunnel.ps1')
)
foreach ($path in $paths) {
    if (-not (Test-Path -LiteralPath $path)) { throw "Missing tunnel script: $path" }
    $tokens = $null
    $parseErrors = $null
    [System.Management.Automation.Language.Parser]::ParseFile($path, [ref]$tokens, [ref]$parseErrors) | Out-Null
    if ($parseErrors.Count -gt 0) {
        $details = ($parseErrors | ForEach-Object { $_.Message }) -join '; '
        throw "PowerShell syntax errors in $path : $details"
    }
}
$runner = Get-Content -Raw -LiteralPath $paths[0]
if ($runner -notmatch '127\.0\.0\.1') { throw 'Tunnel runner must use a loopback-only origin check.' }
if ($runner -notmatch '--token-file') { throw 'Tunnel runner must use token-file authentication.' }
if ($runner -match '(?<!-)--token\s') { throw 'Tunnel runner must not pass the raw token on the command line.' }
if ($runner -match 'Get-Content[^\r\n]*TokenFile') { throw 'Tunnel runner must not read the secret token into PowerShell memory.' }
if ($runner -notmatch 'Length -eq 0') { throw 'Tunnel runner must reject an empty token file.' }
$installer = Get-Content -Raw -LiteralPath $paths[1]
if ($installer -notmatch 'WindowsIdentity\]::GetCurrent\(\)\.Name') { throw 'Installer must use the canonical current Windows identity.' }
if ($installer -notmatch 'LogonType Interactive') { throw 'Scheduled task must run only in the interactive user session.' }
$guide = Get-Content -Raw -LiteralPath (Join-Path $root 'docs\SECURE_PC_TUNNEL.md')
if ($guide -notmatch 'Cloudflare Access') { throw 'Setup guide must require Cloudflare Access.' }
if ($guide -notmatch '11434') { throw 'Setup guide must warn against exposing Ollama.' }
Write-Host 'Secure tunnel PowerShell syntax and guardrail checks passed.'