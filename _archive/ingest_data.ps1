# PowerShell script to ingest Wazuh data into RAG

Write-Host "🚀 Ingesting Wazuh data into RAG..." -ForegroundColor Green

# Ingest last 24 hours of alerts
try {
    $body = @{
        hours = 24
    } | ConvertTo-Json
    
    Write-Host "📥 Sending request to RAG server..." -ForegroundColor Yellow
    $response = Invoke-RestMethod -Uri "http://localhost:8000/ingest" -Method POST -Body $body -ContentType "application/json"
    
    Write-Host "✅ Ingest Response:" -ForegroundColor Green
    Write-Host $response -ForegroundColor White
    
    # Parse response to show details
    $data = $response | ConvertFrom-Json
    Write-Host "📊 Alerts Processed: $($data.alerts_processed)" -ForegroundColor Cyan
    Write-Host "🚨 Incidents Created: $($data.incidents_created)" -ForegroundColor Red
    Write-Host "📚 Documents Added: $($data.documents_added)" -ForegroundColor Blue
    
} catch {
    Write-Host "❌ Ingest Error:" -ForegroundColor Red
    Write-Host $_.Exception.Message -ForegroundColor Red
}

Write-Host "`n🎉 Ingestion Complete!" -ForegroundColor Green
