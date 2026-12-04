# One-command local development startup for TaskFlow Pro on Windows PowerShell
$ErrorActionPreference = "Stop"

Write-Host "Starting TaskFlow Pro Backend on http://127.0.0.1:8000 ..." -ForegroundColor Cyan
$backendJob = Start-Job -ScriptBlock {
    param($root)
    Set-Location "$root\backend"
    $env:PYTHONPATH = "$root\backend\.venv\Lib\site-packages;$root\backend\src"
    python -m uvicorn main:app --host 127.0.0.1 --port 8000 --reload
} -ArgumentList (Resolve-Path "$PSScriptRoot\..\..")

Write-Host "Starting TaskFlow Pro Frontend on http://127.0.0.1:5173 ..." -ForegroundColor Green
Set-Location "$PSScriptRoot\..\..\frontend"
npm run dev

Stop-Job $backendJob -ErrorAction SilentlyContinue
Remove-Job $backendJob -ErrorAction SilentlyContinue

