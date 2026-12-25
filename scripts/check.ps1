# Runs all Phase 1 checks on Windows PowerShell.
# Usage (from repo root):  .\scripts\check.ps1
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot

Write-Host "== Backend tests ==" -ForegroundColor Cyan
Push-Location "$root\backend"
try {
    & .\.venv\Scripts\python.exe -m ruff check .
    if ($LASTEXITCODE -ne 0) { throw "ruff failed" }
    & .\.venv\Scripts\python.exe -m pytest
    if ($LASTEXITCODE -ne 0) { throw "pytest failed" }
} finally { Pop-Location }

Write-Host "== Frontend checks ==" -ForegroundColor Cyan
Push-Location "$root\frontend"
try {
    npm run typecheck; if ($LASTEXITCODE -ne 0) { throw "typecheck failed" }
    npm test;          if ($LASTEXITCODE -ne 0) { throw "frontend tests failed" }
    npm run build;     if ($LASTEXITCODE -ne 0) { throw "build failed" }
} finally { Pop-Location }

Write-Host "All checks passed." -ForegroundColor Green
