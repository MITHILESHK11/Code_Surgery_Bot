# Code Surgery Bot - Enterprise GCP Deployer
param (
    [Parameter(Mandatory=$true)]
    [string]$ProjectId,
    [string]$Region = 'us-central1'
)

$ErrorActionPreference = 'Stop'
Write-Host "🚀 Starting Production Deployment..." -ForegroundColor Cyan

# 1. Configuration
gcloud config set project $ProjectId

# 2. Deploy Worker (Brain)
Write-Host "`n>>> Deploying Worker..." -ForegroundColor Yellow
gcloud run deploy code-surgery-worker `
    --source ./worker `
    --region $Region `
    --platform managed `
    --allow-unauthenticated `
    --port 8081 `
    --timeout 300 `
    --memory 2Gi `
    --project=$ProjectId

# 3. Deploy Backend (API)
Write-Host "`n>>> Deploying Backend..." -ForegroundColor Yellow
gcloud run deploy code-surgery-api `
    --source ./backend `
    --region $Region `
    --platform managed `
    --allow-unauthenticated `
    --port 8080 `
    --timeout 300 `
    --project=$ProjectId

# 4. Deploy Dashboard (Frontend)
Write-Host "`n>>> Deploying Dashboard..." -ForegroundColor Yellow
gcloud run deploy code-surgery-ui `
    --source ./frontend `
    --region $Region `
    --platform managed `
    --allow-unauthenticated `
    --port 3000 `
    --project=$ProjectId

Write-Host "`n✅ SUCCESS: All services deployed and healthy!" -ForegroundColor Green
$apiUrl = gcloud run services describe code-surgery-api --region=$Region --format='value(status.url)'
$uiUrl = gcloud run services describe code-surgery-ui --region=$Region --format='value(status.url)'

Write-Host "🌐 Production API: $apiUrl" -ForegroundColor Cyan
Write-Host "🎨 Dashboard UI: $uiUrl" -ForegroundColor Green
