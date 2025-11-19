# Guida di Installazione - Sales Service

## Prerequisiti

- Python 3.11+
- Docker e Docker Compose (opzionale ma raccomandato)
- PostgreSQL 15+ (se non usi Docker)
- Redis 7+ (se non usi Docker)
- Chiave pubblica RS256 per autenticazione JWT

## Opzione 1: Installazione con Docker (Raccomandato)

### 1. Prepara l'ambiente

```powershell
# Crea la cartella per le chiavi
New-Item -ItemType Directory -Force -Path keys

# Copia la tua chiave pubblica RS256
Copy-Item path\to\your\public.pem keys\public.pem
```

### 2. Configura le variabili d'ambiente

```powershell
# Copia il file di esempio
Copy-Item .env.example .env

# Modifica .env con le tue credenziali
notepad .env
```

Esempio `.env`:

```env
DATABASE_URL=postgresql+asyncpg://salesuser:salespass123@db:5432/sales_db
REDIS_HOST=redis
REDIS_PORT=6379
REDIS_PASSWORD=your_secure_redis_password
REDIS_CHANNEL=listing_events
AUTH_PUBLIC_KEY_PATH=/app/keys/public.pem
AUTH_ALGORITHM=RS256
DEBUG=False
```

### 3. Prepara docker-compose

```powershell
# Copia il file di esempio
Copy-Item docker-compose.example.yml docker-compose.yml

# Modifica le password in docker-compose.yml
notepad docker-compose.yml
```

### 4. Avvia i servizi

```powershell
# Build e avvio
docker-compose up -d

# Verifica i log
docker-compose logs -f sales-service

# Verifica lo stato
docker-compose ps
```

### 5. Verifica l'installazione

```powershell
# Health check
curl http://localhost:8000/health

# Documentazione API
Start-Process "http://localhost:8000/docs"
```

## Opzione 2: Installazione Manuale

### 1. Installa le dipendenze

```powershell
# Crea un virtual environment
python -m venv venv

# Attiva il virtual environment
.\venv\Scripts\Activate.ps1

# Installa le dipendenze
pip install -r requirements.txt
```

### 2. Configura PostgreSQL

```powershell
# Connettiti a PostgreSQL
psql -U postgres

# Crea database e utente
CREATE DATABASE sales_db;
CREATE USER salesuser WITH PASSWORD 'salespass123';
GRANT ALL PRIVILEGES ON DATABASE sales_db TO salesuser;
\q
```

### 3. Configura Redis

```powershell
# Installa Redis per Windows (o usa Docker)
# https://github.com/microsoftarchive/redis/releases

# Avvia Redis con password
redis-server --requirepass your_redis_password
```

### 4. Configura variabili d'ambiente

```powershell
# Copia e modifica .env
Copy-Item .env.example .env
notepad .env
```

Modifica `DATABASE_URL` e `REDIS_HOST` per puntare a localhost:

```env
DATABASE_URL=postgresql+asyncpg://salesuser:salespass123@localhost:5432/sales_db
REDIS_HOST=localhost
REDIS_PASSWORD=your_redis_password
```

### 5. Prepara le chiavi

```powershell
# Crea la directory
New-Item -ItemType Directory -Force -Path keys

# Copia la chiave pubblica
Copy-Item path\to\your\public.pem keys\public.pem
```

### 6. Inizializza il database

```powershell
# Le tabelle saranno create automaticamente all'avvio
# Oppure usa questo script Python:
python -c "
import asyncio
from app.database import init_db
asyncio.run(init_db())
print('Database initialized!')
"
```

### 7. Avvia il servizio

```powershell
# Modalità sviluppo (con reload automatico)
.\run_dev.ps1

# Oppure modalità produzione
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

## Verifica Installazione

### 1. Health Check

```powershell
curl http://localhost:8000/health
```

Risposta attesa:

```json
{
  "status": "healthy",
  "service": "Sales Service",
  "version": "1.0.0"
}
```

### 2. API Documentation

Apri nel browser:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

### 3. Test Worker Redis

```powershell
# Pubblica un evento di test
python test_redis_event.py INSERT 1

# Verifica nei log del servizio
docker-compose logs -f sales-service
# Oppure (modalità manuale):
# Controlla l'output del terminale uvicorn
```

### 4. Test API

```powershell
# Cerca listing per printing_id
curl http://localhost:8000/api/v1/market/printing/123

# Cerca listing per user_id
curl http://localhost:8000/api/v1/market/user/456
```

## Troubleshooting

### Errore: "Failed to connect to Redis"

```powershell
# Verifica che Redis sia attivo
docker ps | Select-String redis
# Oppure
redis-cli -a your_password PING
```

### Errore: "Could not connect to database"

```powershell
# Verifica connessione Postgres
docker exec -it sales-postgres psql -U salesuser -d sales_db -c "SELECT 1;"
# Oppure
psql -U salesuser -d sales_db -c "SELECT 1;"
```

### Errore: "Public key not found"

```powershell
# Verifica che il file esista
Test-Path keys\public.pem

# Verifica il path nel .env
Get-Content .env | Select-String "AUTH_PUBLIC_KEY_PATH"
```

### I log non mostrano eventi processati

```powershell
# Verifica che il worker sia attivo
docker-compose logs sales-service | Select-String "Starting to listen"

# Pubblica un evento di test
python test_redis_event.py INSERT 999

# Verifica il database
docker exec -it sales-postgres psql -U salesuser -d sales_db -c "SELECT * FROM listings WHERE id=999;"
```

## Configurazione Produzione

### 1. Variabili d'ambiente sicure

```env
# NON usare password di default!
DATABASE_URL=postgresql+asyncpg://salesuser:STRONG_PASSWORD@db:5432/sales_db
REDIS_PASSWORD=STRONG_REDIS_PASSWORD
DEBUG=False
```

### 2. CORS

Modifica `app/main.py` per limitare le origini:

```python
app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://yourdomain.com"],  # Lista domini autorizzati
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)
```

### 3. Rate Limiting

Installa e configura slowapi:

```powershell
pip install slowapi
```

### 4. Logging

Configura logging strutturato per aggregazione:

```python
import logging.config
logging.config.dictConfig({
    'version': 1,
    'formatters': {
        'json': {
            'class': 'pythonjsonlogger.jsonlogger.JsonFormatter'
        }
    },
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
            'formatter': 'json'
        }
    },
    'root': {
        'level': 'INFO',
        'handlers': ['console']
    }
})
```

### 5. Monitoraggio

Aggiungi Prometheus metrics:

```powershell
pip install prometheus-fastapi-instrumentator
```

In `app/main.py`:

```python
from prometheus_fastapi_instrumentator import Instrumentator

Instrumentator().instrument(app).expose(app)
```

### 6. SSL/TLS

Usa un reverse proxy (nginx, traefik) per terminazione SSL:

```yaml
# traefik example
labels:
  - "traefik.enable=true"
  - "traefik.http.routers.sales.rule=Host(`sales.yourdomain.com`)"
  - "traefik.http.routers.sales.tls=true"
  - "traefik.http.routers.sales.tls.certresolver=letsencrypt"
```

## Backup e Ripristino

### Backup Database

```powershell
# Docker
docker exec -t sales-postgres pg_dump -U salesuser sales_db > backup_$(Get-Date -Format 'yyyyMMdd_HHmmss').sql

# Locale
pg_dump -U salesuser sales_db > backup.sql
```

### Ripristino

```powershell
# Docker
Get-Content backup.sql | docker exec -i sales-postgres psql -U salesuser -d sales_db

# Locale
psql -U salesuser -d sales_db < backup.sql
```

## Aggiornamento

```powershell
# Pull ultima versione
git pull origin main

# Rebuild Docker
docker-compose down
docker-compose build --no-cache
docker-compose up -d

# Verifica
docker-compose logs -f sales-service
```

## Supporto

Per problemi o domande, controlla:
- Logs: `docker-compose logs -f sales-service`
- Database: `docker exec -it sales-postgres psql -U salesuser -d sales_db`
- Redis: `docker exec -it sales-redis redis-cli -a password`

