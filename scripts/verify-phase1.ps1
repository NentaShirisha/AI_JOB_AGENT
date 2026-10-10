# Phase 1 verification: Django checks + tests + frontend build
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot

Set-Location $Root
if (-not (Test-Path ".\.venv\Scripts\python.exe")) {
    Write-Error "Virtual environment not found. Run: python -m venv .venv"
}

$py = ".\.venv\Scripts\python.exe"
& $py backend\manage.py check
& $py backend\manage.py test accounts candidates --verbosity 2

Set-Location frontend
npm run test

Write-Host "`nPhase 1 verification passed." -ForegroundColor Green
