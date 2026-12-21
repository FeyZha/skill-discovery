# Local Windows preview. Without -Apply this only renders the selected rules.
[CmdletBinding()]
param(
    [ValidateSet("codex","both")][string]$Client,
    [switch]$Apply,
    [switch]$AutoStart,
    [string]$Python = 'python.exe'
)
$ErrorActionPreference = "Stop"
$pythonExe = (Get-Command $Python -CommandType Application | Select-Object -First 1).Source
$installer = Join-Path $PSScriptRoot "tools\install_pool.py"
$preview = Join-Path $PSScriptRoot "tools\preview.py"
$state = Join-Path $env:USERPROFILE ".local\share\skill-discovery"
$venv = Join-Path $state "venv"
$runtime = Join-Path $venv "Scripts\python.exe"
function Invoke-DiscoveryPython {
    param([string]$Executable, [string[]]$Arguments)
    & $Executable -X utf8 -B @Arguments
    if ($LASTEXITCODE -ne 0) { throw "Python exited with code $LASTEXITCODE" }
}
Invoke-DiscoveryPython $pythonExe @('-c','import sys; sys.exit(0 if sys.version_info >= (3,10) else 1)')
if (!$Apply) {
    if ($AutoStart) { throw "-AutoStart requires -Apply" }
    if (!$Client) {
        $Client = "codex"
        if (Test-Path -LiteralPath (Join-Path $env:USERPROFILE ".gemini\config\skills\skill-advisor\SKILL.md")) {
            $Client = "both"
        }
    }
    Write-Output "Preview only. No write, download or background task."
    Invoke-DiscoveryPython $pythonExe @($preview, $Client)
    return
}
if (!(Test-Path -LiteralPath $runtime -PathType Leaf)) {
    Invoke-DiscoveryPython $pythonExe @('-m','venv',$venv)
}
Invoke-DiscoveryPython $runtime @('-m','pip','install','--disable-pip-version-check','--only-binary=:all:','-r',(Join-Path $PSScriptRoot 'requirements.txt'))
$installArgs = @($installer,'--apply')
if ($Client) { $installArgs += @('--client',$Client) }
Invoke-DiscoveryPython $runtime $installArgs
Invoke-DiscoveryPython $runtime @($preview,'installed','--compare')
if ($AutoStart) {
    & (Join-Path $PSScriptRoot 'tools\watch_pool.ps1') -Action Restart
}
Write-Output 'Open a new conversation in your selected client. The local catalog contains only skills already available on this PC.'
