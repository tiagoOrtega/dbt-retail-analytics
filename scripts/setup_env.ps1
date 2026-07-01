# setup_env.ps1 — Create virtual environment and install all project dependencies
#
# Usage:
#   .\scripts\setup_env.ps1
#
# After running, copy profiles.template.yml to .dbt\profiles.yml and fill in credentials.

$ErrorActionPreference = "Stop"
$Root = Split-Path $PSScriptRoot -Parent

function Banner($msg) { Write-Host "`n=== $msg ===" -ForegroundColor Cyan }
function OK($msg)     { Write-Host "  [OK] $msg"   -ForegroundColor Green }
function Warn($msg)   { Write-Host "  [!]  $msg"   -ForegroundColor Yellow }
function Fail($msg)   { Write-Host "  [X]  $msg"   -ForegroundColor Red; exit 1 }

Banner "Python virtual environment setup"

# --- Find Python 3.12 ---
$python = $null
foreach ($candidate in @("python3.12", "python3", "python")) {
    $cmd = Get-Command $candidate -ErrorAction SilentlyContinue
    if ($cmd) {
        $ver = & $cmd.Source --version 2>&1
        if ($ver -match "Python 3\.1[2-9]|Python 3\.[2-9][0-9]") {
            $python = $cmd.Source
            OK "Found $ver at $python"
            break
        }
    }
}
if (-not $python) {
    Fail "Python 3.12+ not found. Download from https://www.python.org/downloads/"
}

# --- Create virtual environment ---
$venv = Join-Path $Root ".venv"
if (-not (Test-Path $venv)) {
    Warn "Creating virtual environment at .venv ..."
    & $python -m venv $venv
    OK "Virtual environment created"
} else {
    OK ".venv already exists, skipping creation"
}

# --- Upgrade pip + install dependencies ---
$pip = Join-Path $venv "Scripts\pip.exe"
Warn "Upgrading pip ..."
& $pip install --upgrade pip -q

Warn "Installing dependencies from requirements.txt ..."
& $pip install -r "$Root\requirements.txt"
if ($LASTEXITCODE -ne 0) { Fail "pip install failed" }
OK "All dependencies installed"

# --- Verify dbt ---
$dbt = Join-Path $venv "Scripts\dbt.exe"
$dbtVer = & $dbt --version 2>&1 | Select-Object -First 3
OK "dbt version:"
$dbtVer | ForEach-Object { Write-Host "       $_" }

# --- Set up .dbt/profiles.yml if missing ---
Banner "Snowflake connection profile"
$dbtDir      = Join-Path $Root ".dbt"
$profilesDst = Join-Path $dbtDir "profiles.yml"
$profilesSrc = Join-Path $Root  "profiles.template.yml"

if (-not (Test-Path $profilesDst)) {
    if (Test-Path $profilesSrc) {
        New-Item -ItemType Directory -Force $dbtDir | Out-Null
        Copy-Item $profilesSrc $profilesDst
        Write-Host ""
        Write-Host "  ACTION REQUIRED:" -ForegroundColor Red
        Write-Host "  Edit the file below and fill in your Snowflake credentials:" -ForegroundColor Yellow
        Write-Host "  $profilesDst" -ForegroundColor Yellow
        Write-Host ""
        Write-Host "  Fields to update:  account, user, password, warehouse" -ForegroundColor Yellow
    } else {
        Warn "profiles.template.yml not found — create .dbt\profiles.yml manually"
        Warn "See: https://docs.getdbt.com/docs/core/connect-data-platform/snowflake-setup"
    }
} else {
    OK ".dbt\profiles.yml already exists"
}

Banner "Setup complete"
Write-Host ""
Write-Host "  Next steps:"
Write-Host "    1. Edit .dbt\profiles.yml with your Snowflake credentials (if not done)"
Write-Host "    2. Run the full pipeline:"
Write-Host "         .\scripts\run_pipeline.ps1"
Write-Host ""
