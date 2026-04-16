# PowerShell script to test RAG server
# Fix for PowerShell curl issues

Write-Host "🚀 Testing RAG Server Ingestion..." -ForegroundColor Green

# Test 1: Ingest data
try {
    $body = @{
        hours = 24
    } | ConvertTo-Json
    
    $response = Invoke-RestMethod -Uri "http://localhost:8000/ingest" -Method POST -Body $body -ContentType "application/json"
    Write-Host "✅ Ingest Response:" -ForegroundColor Yellow
    Write-Host $response -ForegroundColor White
} catch {
    Write-Host "❌ Ingest Error:" -ForegroundColor Red
    Write-Host $_.Exception.Message -ForegroundColor Red
}

Write-Host "`n🤖 Testing RAG Server AI Query..." -ForegroundColor Green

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

Write-Host "`n📊 Testing RAG Server Stats..." -ForegroundColor Green

# Test 3: Get stats
try {
    $response = Invoke-RestMethod -Uri "http://localhost:8000/stats" -Method GET
    Write-Host "✅ Server Stats:" -ForegroundColor Yellow
    Write-Host $response -ForegroundColor White
} catch {
    Write-Host "❌ Stats Error:" -ForegroundColor Red
    Write-Host $_.Exception.Message -ForegroundColor Red
}

Write-Host "`n🎉 RAG Server Testing Complete!" -ForegroundColor Green
