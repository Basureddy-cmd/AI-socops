# PowerShell Script to Properly Restart Backend

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Restarting Backend - Incident Management" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan

# Step 1: Kill all Python processes
Write-Host "`n[1/4] Killing all Python processes..." -ForegroundColor Yellow
Get-Process python -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
Write-Host "✓ Python processes killed" -ForegroundColor Green

# Step 2: Wait for port to be released
Write-Host "`n[2/4] Waiting 3 seconds for port to be released..." -ForegroundColor Yellow
Start-Sleep -Seconds 3
Write-Host "✓ Wait complete" -ForegroundColor Green

# Step 3: Start backend
Write-Host "`n[3/4] Starting backend..." -ForegroundColor Yellow
Write-Host "Running: python backend/app.py" -ForegroundColor Cyan
python backend/app.py

# Step 4: Instructions
Write-Host "`n[4/4] Backend started!" -ForegroundColor Green
Write-Host "`nNext steps:" -ForegroundColor Cyan
Write-Host "1. Refresh browser: http://localhost:3000/incidents" -ForegroundColor White
Write-Host "2. Check for incidents (should not be empty)" -ForegroundColor White
Write-Host "3. Check browser console (should not show 404 errors)" -ForegroundColor White
