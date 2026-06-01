#Requires -Version 5.1
<#
  Project Ultron - launch script
#>
param(
    [int]$Port = 7000,
    [string]$BindHost = "127.0.0.1"
)

$ErrorActionPreference = "Stop"
Set-Location -Path $PSScriptRoot

function Write-Step($msg) { Write-Host ""; Write-Host ("==> " + $msg) -ForegroundColor Cyan }

# 1. Find Python
Write-Step "Checking for Python"
$pyExe = $null
foreach ($c in @("python", "py")) {
    $cmd = Get-Command $c -ErrorAction SilentlyContinue
    if ($cmd) { $pyExe = $cmd.Source; break }
}
if (-not $pyExe) { Write-Host "Python not found. Install Python 3.11+"; exit 1 }
Write-Host ("Using: " + $pyExe)

# 2. Create venv if missing
$venvPy = Join-Path $PSScriptRoot "venv\Scripts\python.exe"
if (-not (Test-Path $venvPy)) {
    Write-Step "Creating virtual environment"
    & $pyExe -m venv venv
}
if (-not (Test-Path $venvPy)) { Write-Host "Failed to create venv"; exit 1 }

# 3. Install deps
Write-Step "Installing dependencies"
& $venvPy -m pip install --upgrade pip --quiet
& $venvPy -m pip install -r requirements.txt --quiet
if ($LASTEXITCODE -ne 0) { Write-Host "pip install failed"; exit 1 }

# 4. Ensure data dir
$null = New-Item -ItemType Directory -Path "data" -Force

# 5. Start
Write-Step ("Starting Project Ultron at http://{0}:{1}" -f $BindHost, $Port)
Write-Host "Press Ctrl+C to stop.`n"
& $venvPy -m uvicorn app:app --host $BindHost --port $Port
