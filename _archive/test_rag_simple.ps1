# Simple PowerShell script to test RAG server

Write-Host "🚀 Testing RAG Server..." -ForegroundColor Green

# Test 1: Health check
try {
    $response = Invoke-RestMethod -Uri "http://localhost:8000/" -Method GET
    Write-Host "✅ Health Check:" -ForegroundColor Yellow
    Write-Host $response -ForegroundColor White
} catch {
    Write-Host "❌ Health Error:" -ForegroundColor Red
    Write-Host $_.Exception.Message -ForegroundColor Red
}

Write-Host "`n🤖 Testing AI Query..." -ForegroundColor Green

# Test 2: Ask AI question
try {
    $body = @{
        query = "Explain SSH brute force attacks"
        use_correlation = $true
    } | ConvertTo-Json
    
    $response = Invoke-RestMethod -Uri "http://localhost:8000/ask" -Method POST -Body $body -ContentType "application/json"
    Write-Host "✅ AI Response:" -ForegroundColor Yellow
    Write-Host $response -ForegroundColor White
} catch {
    Write-Host "❌ AI Query Error:" -ForegroundColor Red
    Write-Host $_.Exception.Message -ForegroundColor Red
}

Write-Host "`n🎉 Testing Complete!" -ForegroundColor Green
