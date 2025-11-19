# Sales Service - Command Cheatsheet

Comandi rapidi per operazioni comuni.

## 🚀 Quick Start

```powershell
# Setup completo in 3 comandi
Copy-Item .env.example .env; Copy-Item docker-compose.example.yml docker-compose.yml
docker-compose up -d
curl http://localhost:8000/health
```

## 🐳 Docker Commands

### Gestione Servizi

```powershell
# Avvia tutto
docker-compose up -d

# Avvia con logs
docker-compose up

# Stop
docker-compose down

# Stop + rimuovi volumi
docker-compose down -v

# Restart singolo servizio
docker-compose restart sales-service

# Rebuild dopo modifiche
docker-compose up -d --build

# Scala il servizio
docker-compose up -d --scale sales-service=3
```

### Logs e Debug

```powershell
# Logs in follow
docker-compose logs -f sales-service

# Ultimi 100 log
docker-compose logs --tail=100 sales-service

# Logs tutti i servizi
docker-compose logs -f

# Shell nel container
docker-compose exec sales-service bash

# Shell root
docker-compose exec -u root sales-service bash
```

### Health & Status

```powershell
# Status containers
docker-compose ps

# Stats risorse
docker stats

# Inspect container
docker inspect sales-service

# Health check manuale
docker-compose exec sales-service curl http://localhost:8000/health
```

## 🗄️ Database Commands

### Postgres

```powershell
# Connessione interattiva
docker-compose exec db psql -U salesuser -d sales_db

# Query singola
docker-compose exec db psql -U salesuser -d sales_db -c "SELECT COUNT(*) FROM listings;"

# List tabelle
docker-compose exec db psql -U salesuser -d sales_db -c "\dt"

# Describe tabella
docker-compose exec db psql -U salesuser -d sales_db -c "\d listings"

# Backup
docker-compose exec -T db pg_dump -U salesuser sales_db > backup_$(Get-Date -Format 'yyyyMMdd').sql

# Restore
Get-Content backup.sql | docker-compose exec -T db psql -U salesuser -d sales_db

# Drop e ricrea DB
docker-compose exec db psql -U salesuser -c "DROP DATABASE IF EXISTS sales_db;"
docker-compose exec db psql -U salesuser -c "CREATE DATABASE sales_db;"
```

### Query Utili

```sql
-- Top 10 listing più economiche per carta
SELECT * FROM listings 
WHERE printing_id = 123 AND is_visible = true 
ORDER BY price ASC 
LIMIT 10;

-- Count per utente
SELECT user_id, COUNT(*) as total_listings 
FROM listings 
WHERE is_active = true 
GROUP BY user_id 
ORDER BY total_listings DESC;

-- Statistiche prezzi per carta
SELECT 
    printing_id,
    COUNT(*) as listings_count,
    MIN(price) as min_price,
    AVG(price) as avg_price,
    MAX(price) as max_price
FROM listings
WHERE is_visible = true AND is_active = true
GROUP BY printing_id
HAVING COUNT(*) > 5;

-- Listing create oggi
SELECT * FROM listings 
WHERE DATE(created_at) = CURRENT_DATE;
```

## 🔴 Redis Commands

### Gestione

```powershell
# CLI interattiva
docker-compose exec redis redis-cli -a YOUR_PASSWORD

# Ping
docker-compose exec redis redis-cli -a YOUR_PASSWORD PING

# Info
docker-compose exec redis redis-cli -a YOUR_PASSWORD INFO

# Monitora tutti i comandi
docker-compose exec redis redis-cli -a YOUR_PASSWORD MONITOR
```

### PubSub

```powershell
# Subscribe al canale (in una finestra)
docker-compose exec redis redis-cli -a YOUR_PASSWORD SUBSCRIBE listing_events

# Pubblica evento (in altra finestra)
docker-compose exec redis redis-cli -a YOUR_PASSWORD PUBLISH listing_events '{"event_type":"INSERT","data":{"id":1}}'

# Lista subscribers attivi
docker-compose exec redis redis-cli -a YOUR_PASSWORD PUBSUB CHANNELS

# Numero subscribers per canale
docker-compose exec redis redis-cli -a YOUR_PASSWORD PUBSUB NUMSUB listing_events
```

## 🧪 Testing

### API Tests

```powershell
# Health check
curl http://localhost:8000/health

# Cerca listing per carta
curl http://localhost:8000/api/v1/market/printing/123

# Con filtri
curl "http://localhost:8000/api/v1/market/printing/123?is_foil=true&min_price=10&max_price=50"

# Listing utente
curl http://localhost:8000/api/v1/market/user/456

# Singola listing
curl http://localhost:8000/api/v1/market/listing/789

# Con auth JWT
curl -H "Authorization: Bearer YOUR_TOKEN" http://localhost:8000/api/v1/user/my-listings
```

### Eventi Redis

```powershell
# INSERT
python test_redis_event.py INSERT 1

# UPDATE
python test_redis_event.py UPDATE 1

# DELETE
python test_redis_event.py DELETE 1
```

### Load Testing

```powershell
# Install Apache Bench
# Windows: choco install apache-httpd

# 1000 requests, 10 concurrent
ab -n 1000 -c 10 http://localhost:8000/api/v1/market/printing/123

# Con output dettagliato
ab -n 100 -c 5 -g results.tsv http://localhost:8000/api/v1/market/printing/123
```

## 🔧 Development

### Setup Locale

```powershell
# Virtual environment
python -m venv venv
.\venv\Scripts\Activate.ps1

# Install deps
pip install -r requirements.txt

# Run dev server
.\run_dev.ps1

# O manualmente
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Code Quality

```powershell
# Format con black
black app/

# Check con mypy
mypy app/

# Lint con pylint
pylint app/

# Tests con pytest
pytest tests/ -v

# Coverage
pytest --cov=app tests/
```

## 📊 Monitoring

### Real-time Monitoring

```powershell
# Logs + stats in parallelo
Start-Process powershell -ArgumentList "-NoExit", "-Command", "docker-compose logs -f sales-service"
Start-Process powershell -ArgumentList "-NoExit", "-Command", "docker stats sales-service"
```

### Performance Check

```powershell
# Response time
Measure-Command { curl http://localhost:8000/api/v1/market/printing/123 }

# Con output
$time = Measure-Command { 
    $response = Invoke-WebRequest http://localhost:8000/api/v1/market/printing/123
}
Write-Host "Response time: $($time.TotalMilliseconds)ms"
Write-Host "Status: $($response.StatusCode)"
```

## 🛡️ Maintenance

### Cleanup

```powershell
# Rimuovi container stopped
docker-compose down

# Rimuovi immagini unused
docker image prune -a

# Cleanup completo Docker
docker system prune -a --volumes

# Cleanup logs
docker-compose down
Remove-Item -Recurse -Force logs/
```

### Backup & Restore

```powershell
# Backup completo
$date = Get-Date -Format "yyyyMMdd_HHmmss"
docker-compose exec -T db pg_dump -U salesuser sales_db > "backup_$date.sql"

# Backup con compressione
docker-compose exec -T db pg_dump -U salesuser sales_db | gzip > "backup_$date.sql.gz"

# Restore
Get-Content backup.sql | docker-compose exec -T db psql -U salesuser -d sales_db

# Restore da gz
gunzip -c backup.sql.gz | docker-compose exec -T db psql -U salesuser -d sales_db
```

### Updates

```powershell
# Pull ultima versione
git pull origin main

# Rebuild
docker-compose down
docker-compose build --no-cache
docker-compose up -d

# Verifica
docker-compose logs -f sales-service
```

## 🚨 Troubleshooting

### Container non parte

```powershell
# Verifica errori
docker-compose logs sales-service

# Verifica config
docker-compose config

# Ricrea da zero
docker-compose down -v
docker-compose up -d --force-recreate
```

### Database connection failed

```powershell
# Verifica DB è up
docker-compose ps db

# Test connessione
docker-compose exec db psql -U salesuser -d sales_db -c "SELECT 1;"

# Verifica password in .env
Get-Content .env | Select-String "DATABASE_URL"

# Restart DB
docker-compose restart db
```

### Redis connection failed

```powershell
# Verifica Redis è up
docker-compose ps redis

# Test connessione
docker-compose exec redis redis-cli -a YOUR_PASSWORD PING

# Verifica password
Get-Content .env | Select-String "REDIS_PASSWORD"

# Restart Redis
docker-compose restart redis
```

### Worker non processa eventi

```powershell
# Verifica subscription
docker-compose logs sales-service | Select-String "subscribed to listing_events"

# Test manuale
python test_redis_event.py INSERT 999

# Verifica in DB
docker-compose exec db psql -U salesuser -d sales_db -c "SELECT * FROM listings WHERE id=999;"

# Restart worker
docker-compose restart sales-service
```

### High memory usage

```powershell
# Check memory
docker stats --no-stream

# Limita memoria in docker-compose.yml
# deploy:
#   resources:
#     limits:
#       memory: 512M

# Restart con nuovi limiti
docker-compose up -d
```

## 📝 Environment Variables

### View Current

```powershell
# Mostra .env
Get-Content .env

# Mostra env nel container
docker-compose exec sales-service env | grep -E "DATABASE|REDIS|AUTH"
```

### Update Runtime

```powershell
# Modifica .env
notepad .env

# Restart per applicare
docker-compose restart sales-service

# Verifica
docker-compose logs sales-service | Select-String "Starting Sales Service"
```

## 🔐 Security

### Rotate Passwords

```powershell
# 1. Genera nuove password
$dbPass = -join ((65..90) + (97..122) + (48..57) | Get-Random -Count 20 | % {[char]$_})
$redisPass = -join ((65..90) + (97..122) + (48..57) | Get-Random -Count 20 | % {[char]$_})

# 2. Aggiorna .env
# DATABASE_URL=...new_password...
# REDIS_PASSWORD=new_password

# 3. Aggiorna docker-compose.yml
# POSTGRES_PASSWORD: new_password
# redis-server --requirepass new_password

# 4. Ricrea containers
docker-compose down -v
docker-compose up -d
```

### Check Keys

```powershell
# Verifica chiave pubblica esiste
Test-Path keys\public.pem

# Verifica è leggibile nel container
docker-compose exec sales-service cat /app/keys/public.pem

# Verifica permissions (read-only)
docker-compose exec sales-service ls -la /app/keys/
```

## 📦 Production Deployment

### Pre-deployment Checklist

```powershell
# 1. Run tests
pytest tests/

# 2. Check linting
pylint app/

# 3. Build image
docker build -t sales-service:latest .

# 4. Tag version
docker tag sales-service:latest sales-service:1.0.0

# 5. Push to registry
docker push your-registry/sales-service:1.0.0

# 6. Deploy
kubectl apply -f k8s/
```

### Post-deployment

```powershell
# Verifica pods
kubectl get pods -l app=sales-service

# Check logs
kubectl logs -f deployment/sales-service

# Health check
kubectl exec -it deployment/sales-service -- curl localhost:8000/health

# Rollback se necessario
kubectl rollout undo deployment/sales-service
```

---

**Tip**: Salva questo file come riferimento rapido! 🚀

