# Script PowerShell per avviare il servizio in modalità sviluppo

Write-Host "=== Starting Sales Service (Development Mode) ===" -ForegroundColor Green

# Verifica che .env esista
if (-not (Test-Path .env)) {
    Write-Host "Warning: .env file not found" -ForegroundColor Yellow
    Write-Host "Creating .env from .env.example..."
    
    if (Test-Path .env.example) {
        Copy-Item .env.example .env
        Write-Host "✓ .env created. Please edit it with your configuration." -ForegroundColor Green
    } else {
        Write-Host "✗ .env.example not found" -ForegroundColor Red
        exit 1
    }
}

# Verifica che i requirements siano installati
try {
    python -c "import fastapi" 2>$null
} catch {
    Write-Host "Installing dependencies..." -ForegroundColor Yellow
    pip install -r requirements.txt
}

# Avvia il servizio
Write-Host "Starting FastAPI server..." -ForegroundColor Green
$env:DEBUG = "True"
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000 --log-level info

