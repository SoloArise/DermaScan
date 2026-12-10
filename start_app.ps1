# DermaScan - build the React frontend and serve everything from FastAPI on one port
$ErrorActionPreference = "Stop"
$root = $PSScriptRoot

Write-Host "Building frontend..." -ForegroundColor Yellow
Set-Location "$root\frontend"
if (-not (Test-Path "node_modules")) { npm install }
npm run build

Set-Location "$root\backend"
Write-Host ""
Write-Host "Open http://127.0.0.1:8000 in your browser (API docs: /docs)" -ForegroundColor Cyan
python -m uvicorn main:app --host 127.0.0.1 --port 8000
