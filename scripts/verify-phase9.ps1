# Phase 9 verification: Django checks, full backend tests, task registration, and frontend build
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot

Set-Location $Root
if (-not (Test-Path ".\.venv\Scripts\python.exe")) {
    Write-Error "Virtual environment not found. Run: python -m venv .venv"
}

$py = ".\.venv\Scripts\python.exe"
& $py backend\manage.py check
& $py backend\manage.py migrate --check
& $py backend\manage.py test
& $py backend\manage.py shell -c "from config.celery import app; required = {'resumes.parse_resume', 'matching.calculate_job_match', 'applications.prepare_application'}; missing = required.difference(app.tasks); raise SystemExit(f'Missing Celery tasks: {missing}') if missing else print('Celery task registration passed.')"

Set-Location frontend
npm run test

Write-Host "`nPhase 9 verification passed." -ForegroundColor Green
