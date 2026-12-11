$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $MyInvocation.MyCommand.Path

Write-Host "Starting ClassMode AI Backend (port 8000)..." -ForegroundColor Cyan
Start-Process -FilePath "$root\backend\.venv\Scripts\python.exe" `
    -ArgumentList "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8000" `
    -WorkingDirectory "$root\backend"

Write-Host "Starting iQOO Office Kit Web Companion (port 5173)..." -ForegroundColor Yellow
Start-Process -FilePath "npm.cmd" `
    -ArgumentList "run", "dev" `
    -WorkingDirectory "$root\office-kit-web"

Start-Sleep -Seconds 3
Start-Process "http://localhost:5173"
Write-Host "ClassMode AI is running at http://localhost:5173" -ForegroundColor Green
