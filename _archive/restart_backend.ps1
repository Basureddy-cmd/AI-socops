# Restart Backend Script
Write-Host "=== SOC Intelligence Backend Restart ===" -ForegroundColor Cyan

# Stop any running Flask processes
Write-Host "`nStopping existing Flask processes..." -ForegroundColor Yellow
$flaskProcesses = Get-Process -Name python -ErrorAction SilentlyContinue | Where-Object { 
    $_.CommandLine -like "*app.py*" -or $_.CommandLine -like "*flask*" 
}

if ($flaskProcesses) {
    foreach ($proc in $flaskProcesses) {
        Write-Host "  Stopping process $($proc.Id)..." -ForegroundColor Gray
        Stop-Process -Id $proc.Id -Force -ErrorAction SilentlyContinue
    }
    Start-Sleep -Seconds 2
    Write-Host "  Stopped!" -ForegroundColor Green
} else {
    Write-Host "  No Flask processes running" -ForegroundColor Gray
}

# Check if backend directory exists
if (-not (Test-Path "backend")) {
    Write-Host "`nError: backend directory not found!" -ForegroundColor Red
    Write-Host "Please run this script from the project root directory" -ForegroundColor Yellow
    exit 1
}

# Start backend
Write-Host "`nStarting Flask backend..." -ForegroundColor Yellow
Write-Host "  Location: backend/app.py" -ForegroundColor Gray
Write-Host "  Port: 5000" -ForegroundColor Gray

Set-Location backend

# Start Flask in a new window
Start-Process powershell -ArgumentList "-NoExit", "-Command", "python app.py" -WindowStyle Normal

Set-Location ..

Write-Host "`nBackend started in new window!" -ForegroundColor Green
Write-Host "`nFrontend should now connect successfully." -ForegroundColor Cyan
Write-Host "If you see ECONNRESET errors, wait 5-10 seconds for backend to fully start." -ForegroundColor Yellow
Write-Host "`nPress any key to exit..." -ForegroundColor Gray
$null = $Host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown")
