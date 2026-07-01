# run_pipeline.ps1 — Full end-to-end pipeline
#
# Usage:
#   .\scripts\run_pipeline.ps1                  # Full run
#   .\scripts\run_pipeline.ps1 -SkipDataLoad    # Skip source data generation
#   .\scripts\run_pipeline.ps1 -SkipPowerBI     # Skip Power BI dashboard generation
#   .\scripts\run_pipeline.ps1 -DbtOnly         # dbt pipeline only (no data load, no PBI)

param(
    [switch]$SkipDataLoad,
    [switch]$SkipDbt,
    [switch]$SkipPowerBI,
    [switch]$DbtOnly
)

$ErrorActionPreference = "Stop"
$Root   = Split-Path $PSScriptRoot -Parent
$python = Join-Path $Root ".venv\Scripts\python.exe"
$dbt    = Join-Path $Root ".venv\Scripts\dbt.exe"

function Banner($msg) { Write-Host "`n>>> $msg" -ForegroundColor Cyan }
function OK($msg)     { Write-Host "    OK: $msg" -ForegroundColor Green }
function Fail($msg)   { Write-Host "    ERROR: $msg" -ForegroundColor Red; exit 1 }

# Guard: virtual environment must exist
if (-not (Test-Path $python)) {
    Write-Host "Virtual environment not found. Run .\scripts\setup_env.ps1 first." -ForegroundColor Red
    exit 1
}

# Guard: profiles.yml must exist
$profilesPath = Join-Path $Root ".dbt\profiles.yml"
if (-not (Test-Path $profilesPath)) {
    Write-Host ".dbt\profiles.yml not found." -ForegroundColor Red
    Write-Host "Copy profiles.template.yml to .dbt\profiles.yml and fill in Snowflake credentials." -ForegroundColor Yellow
    exit 1
}

$runDataLoad = -not $SkipDataLoad -and -not $DbtOnly
$runDbt      = -not $SkipDbt
$runPBI      = -not $SkipPowerBI -and -not $DbtOnly

$start = Get-Date

# =========================================================
# STEP 1 — Load source data into Snowflake
# =========================================================
if ($runDataLoad) {
    Banner "Loading source data into Snowflake"

    $dataScripts = @(
        @{ name="Retail";       file="create_sample_data.py" },
        @{ name="HR";           file="create_hr_data.py" },
        @{ name="Marketing";    file="create_marketing_data.py" },
        @{ name="Supply Chain"; file="create_supply_chain_data.py" }
    )

    foreach ($s in $dataScripts) {
        Write-Host "  Running $($s.name) ($($s.file)) ..." -ForegroundColor Yellow
        & $python "$Root\scripts\$($s.file)"
        if ($LASTEXITCODE -ne 0) { Fail "$($s.file) exited with code $LASTEXITCODE" }
        OK $s.name
    }
}

# =========================================================
# STEP 2 — dbt pipeline
# =========================================================
if ($runDbt) {
    Banner "dbt pipeline"

    $dbtArgs = @("--profiles-dir", "$Root\.dbt", "--project-dir", $Root)

    Write-Host "  dbt deps ..." -ForegroundColor Yellow
    & $dbt deps @dbtArgs
    if ($LASTEXITCODE -ne 0) { Fail "dbt deps failed" }
    OK "dbt deps"

    Write-Host "  dbt seed ..." -ForegroundColor Yellow
    & $dbt seed @dbtArgs
    if ($LASTEXITCODE -ne 0) { Fail "dbt seed failed" }
    OK "dbt seed (2 seed files)"

    Write-Host "  dbt snapshot ..." -ForegroundColor Yellow
    & $dbt snapshot @dbtArgs
    if ($LASTEXITCODE -ne 0) { Fail "dbt snapshot failed" }
    OK "dbt snapshot (SCD Type 2 on customers)"

    Write-Host "  dbt run --threads 8 ..." -ForegroundColor Yellow
    & $dbt run @dbtArgs --threads 8
    if ($LASTEXITCODE -ne 0) { Fail "dbt run failed" }
    OK "dbt run (41 models: Bronze → Silver → Gold → MDM)"

    Write-Host "  dbt test ..." -ForegroundColor Yellow
    & $dbt test @dbtArgs
    if ($LASTEXITCODE -ne 0) {
        Write-Host "    WARNING: some tests failed — check output above" -ForegroundColor Yellow
    } else {
        OK "dbt test"
    }
}

# =========================================================
# STEP 3 — Generate Power BI dashboard
# =========================================================
if ($runPBI) {
    Banner "Generating Power BI dashboard"
    & $python "$Root\scripts\generate_powerbi_report.py"
    if ($LASTEXITCODE -ne 0) { Fail "generate_powerbi_report.py exited with code $LASTEXITCODE" }
    OK "Power BI PBIP generated at powerbi\retail_analytics.pbip"
}

# =========================================================
# Done
# =========================================================
$elapsed = [int](New-TimeSpan $start (Get-Date)).TotalSeconds
Banner "Pipeline complete  (${elapsed}s)"
Write-Host ""
Write-Host "  Open the dashboard:"
Write-Host "    start $Root\powerbi\retail_analytics.pbip"
Write-Host ""
Write-Host "  Or run a quick dbt-only refresh:"
Write-Host "    .\scripts\run_pipeline.ps1 -DbtOnly"
Write-Host ""
