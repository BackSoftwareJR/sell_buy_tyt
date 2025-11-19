# Sales Service - Project Summary

## 📋 Panoramica

Sales Service è un microservizio FastAPI per la gestione di un marketplace di carte collezionabili con sincronizzazione real-time tramite Redis e Postgres.

## 🏗️ Architettura

```
┌─────────────────┐         ┌──────────────────┐
│  Main Database  │         │                  │
│   (Source of    │──Redis──│  Sales Service   │
│     Truth)      │ Events  │  (Read Replica)  │
└─────────────────┘         └──────────────────┘
                                      │
                                      ▼
                            ┌──────────────────┐
                            │   Postgres DB    │
                            │  (Query Engine)  │
                            └──────────────────┘
```

### Flusso Dati

1. **Main DB** → Trigger/Publisher pubblica eventi su Redis
2. **Redis** → Canale `listing_events` trasporta eventi JSON
3. **Worker** → Ascolta Redis e aggiorna Postgres locale
4. **API** → Serve query veloci dal database locale

## 📁 Struttura Progetto

```
sell.takeyourtrade.com/
│
├── app/                           # Application code
│   ├── __init__.py               # Package init
│   ├── config.py                 # Settings con pydantic-settings
│   ├── database.py               # SQLAlchemy async setup
│   ├── models.py                 # Modello Listing + indici
│   ├── worker.py                 # Redis event consumer
│   ├── auth.py                   # JWT RS256 authentication
│   ├── main.py                   # FastAPI app + lifespan
│   └── routers/
│       ├── __init__.py
│       ├── listings.py           # Public market endpoints
│       └── user.py               # Protected user endpoints
│
├── keys/                          # JWT keys (gitignored)
│   └── public.pem                # RS256 public key
│
├── requirements.txt              # Python dependencies
├── Dockerfile                    # Container image
├── docker-compose.example.yml   # Stack orchestration
├── .env.example                  # Environment template
├── .dockerignore                 # Docker build exclusions
│
├── README.md                     # Full documentation
├── INSTALLATION.md               # Detailed setup guide
├── QUICKSTART.md                 # 5-minute quick start
├── PROJECT_SUMMARY.md            # This file
│
├── alembic.ini                   # Database migrations (future)
├── test_redis_event.py           # Redis testing utility
├── run_dev.sh                    # Dev script (bash)
└── run_dev.ps1                   # Dev script (PowerShell)
```

## 🔑 Componenti Chiave

### 1. Configuration (`app/config.py`)
- ✅ Pydantic-settings per type-safe config
- ✅ Supporto .env file
- ✅ Validazione automatica
- ✅ Caching con `@lru_cache`

### 2. Database (`app/database.py`)
- ✅ SQLAlchemy async (asyncpg driver)
- ✅ Connection pooling configurabile
- ✅ Context manager per session lifecycle
- ✅ Auto-initialization delle tabelle

### 3. Models (`app/models.py`)
- ✅ Modello `Listing` completo
- ✅ Enum `CardCondition` type-safe
- ✅ 3 indici compositi ottimizzati
- ✅ Timestamps automatici

### 4. Worker (`app/worker.py`)
- ✅ Redis PubSub listener asincrono
- ✅ Gestione eventi INSERT/UPDATE/DELETE
- ✅ Reconnection automatica con backoff
- ✅ Error handling e logging strutturato
- ✅ Graceful shutdown

### 5. API (`app/routers/`)

#### Public Endpoints (`listings.py`)
- `GET /api/v1/market/printing/{id}` - Cerca vendite per carta
- `GET /api/v1/market/user/{id}` - Vendite di un utente
- `GET /api/v1/market/listing/{id}` - Dettaglio singola vendita
- `GET /api/v1/market/health` - Health check

#### Protected Endpoints (`user.py`)
- `GET /api/v1/user/my-listings` - Le mie vendite (auth)
- `GET /api/v1/user/my-listings/{id}` - Dettaglio (auth)
- `GET /api/v1/user/profile` - Profilo utente (auth)

### 6. Authentication (`app/auth.py`)
- ✅ JWT RS256 verification
- ✅ Chiave pubblica da file
- ✅ Dependencies FastAPI (`get_current_user`)
- ✅ Optional auth support
- ✅ Token payload validation

### 7. Main Application (`app/main.py`)
- ✅ FastAPI app con lifespan management
- ✅ Worker Redis in background task
- ✅ CORS middleware
- ✅ Router registration
- ✅ Auto-generated docs (/docs, /redoc)

## 🗄️ Database Schema

### Table: `listings`

| Column | Type | Constraints | Index |
|--------|------|-------------|-------|
| id | INTEGER | PK | ✅ |
| user_id | INTEGER | NOT NULL | ✅ idx_user_visible |
| printing_id | INTEGER | NOT NULL | ✅ idx_printing_visible, idx_printing_price |
| price | NUMERIC(10,2) | NOT NULL | ✅ idx_printing_price |
| quantity | INTEGER | DEFAULT 1 | - |
| condition | ENUM | DEFAULT 'NEAR_MINT' | - |
| is_foil | BOOLEAN | DEFAULT FALSE | - |
| is_signed | BOOLEAN | DEFAULT FALSE | - |
| is_altered | BOOLEAN | DEFAULT FALSE | - |
| is_first_edition | BOOLEAN | DEFAULT FALSE | - |
| is_visible | BOOLEAN | DEFAULT TRUE | ✅ Composite indexes |
| is_active | BOOLEAN | DEFAULT TRUE | ✅ Composite indexes |
| source_collection_id | INTEGER | NULLABLE | - |
| notes | VARCHAR(500) | NULLABLE | - |
| created_at | DATETIME | AUTO | - |
| updated_at | DATETIME | AUTO | - |

### Indici Ottimizzati

1. **idx_printing_visible** → (printing_id, is_visible, is_active)
   - Query: "Mostra tutte le vendite attive per questa carta"

2. **idx_user_visible** → (user_id, is_visible, is_active)
   - Query: "Mostra tutte le vendite attive di questo utente"

3. **idx_printing_price** → (printing_id, price)
   - Query: "Ordina le vendite per prezzo"

## 🔄 Formato Eventi Redis

### Channel: `listing_events`

```json
{
  "event_type": "INSERT|UPDATE|DELETE",
  "data": {
    "id": 123,
    "user_id": 456,
    "printing_id": 789,
    "price": "10.50",
    "quantity": 1,
    "condition": "NEAR_MINT",
    "is_foil": false,
    "is_visible": true,
    "is_active": true,
    "created_at": "2024-01-15T10:30:00",
    "updated_at": null
  }
}
```

### Event Types

- **INSERT**: Crea nuova listing (o upsert se esiste)
- **UPDATE**: Aggiorna campi specifici
- **DELETE**: Rimuove listing

## 🚀 Deployment

### Development

```powershell
# Setup
.\run_dev.ps1

# Access
http://localhost:8000/docs
```

### Production (Docker)

```powershell
# Build
docker-compose up -d

# Scale
docker-compose up -d --scale sales-service=3

# Monitor
docker-compose logs -f sales-service
```

### Environment Variables

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| DATABASE_URL | ✅ | - | Postgres connection string |
| REDIS_HOST | ✅ | redis | Redis hostname |
| REDIS_PORT | ❌ | 6379 | Redis port |
| REDIS_PASSWORD | ✅ | - | Redis auth password |
| REDIS_CHANNEL | ❌ | listing_events | PubSub channel |
| AUTH_PUBLIC_KEY_PATH | ✅ | /app/keys/public.pem | JWT public key |
| AUTH_ALGORITHM | ❌ | RS256 | JWT algorithm |
| DEBUG | ❌ | False | Debug mode |

## 📊 Performance

### Benchmarks (Stimati)

- **Query Latency**: < 10ms (con indici)
- **Event Processing**: < 100ms (Redis → Postgres)
- **Throughput**: 1000+ req/sec
- **Reconnection Time**: 1-60s (exponential backoff)

### Ottimizzazioni

✅ Indici compositi su query comuni
✅ Connection pooling (10 base, 20 max)
✅ Async I/O end-to-end
✅ Paginazione su tutti gli endpoint list
✅ Query con filtri opzionali

## 🔒 Security

### Implemented

- ✅ JWT RS256 authentication
- ✅ SQL injection prevention (ORM)
- ✅ Password-protected Redis
- ✅ Read-only key mount
- ✅ CORS middleware

### TODO (Production)

- [ ] Rate limiting (slowapi/redis)
- [ ] Input validation strictter
- [ ] API key per service-to-service
- [ ] Audit logging
- [ ] Secrets management (Vault)

## 🧪 Testing

### Manual Tests

```powershell
# Health check
curl http://localhost:8000/health

# Market query
curl http://localhost:8000/api/v1/market/printing/123

# Redis event
python test_redis_event.py INSERT 1
```

### Automated Tests (TODO)

```python
# pytest tests/
tests/
├── test_api.py
├── test_worker.py
├── test_models.py
└── conftest.py
```

## 📈 Monitoring

### Health Checks

- `/health` - Global service health
- `/api/v1/market/health` - Market service health
- Docker healthcheck ogni 30s

### Logging

Structured logging con livelli:
- **INFO**: Startup, shutdown, connections
- **DEBUG**: Event processing, queries (if DEBUG=True)
- **WARNING**: Retry attempts, recoverable errors
- **ERROR**: Unrecoverable errors, exceptions

### Metrics (Opzionali)

Aggiungi Prometheus instrumentation:

```python
from prometheus_fastapi_instrumentator import Instrumentator
Instrumentator().instrument(app).expose(app)
```

## 🛠️ Development Tools

### Utilities

- `test_redis_event.py` - Pubblica eventi di test
- `run_dev.ps1/sh` - Avvio rapido development
- `alembic.ini` - Database migrations (future)

### Docker Commands

```powershell
# Logs
docker-compose logs -f sales-service

# Shell
docker-compose exec sales-service bash

# DB access
docker-compose exec db psql -U salesuser -d sales_db

# Redis CLI
docker-compose exec redis redis-cli -a password
```

## 🔄 CI/CD Pipeline (TODO)

```yaml
# .github/workflows/deploy.yml
name: Deploy Sales Service

on:
  push:
    branches: [main]

jobs:
  test:
    - pytest
    - mypy
    - black --check
    
  build:
    - docker build
    - docker push
    
  deploy:
    - kubectl apply -f k8s/
    - kubectl rollout status
```

## 📦 Dependencies

### Core
- **fastapi** - Web framework
- **uvicorn** - ASGI server
- **sqlalchemy** - ORM async
- **asyncpg** - Postgres driver

### Infrastructure
- **redis** - Event streaming
- **pyjwt** - JWT handling
- **cryptography** - RSA keys

### Configuration
- **pydantic-settings** - Settings management
- **python-dotenv** - .env loading

## 🎯 Roadmap

### Phase 1 (Completed) ✅
- [x] Basic API structure
- [x] Redis worker
- [x] Database models
- [x] JWT authentication
- [x] Docker setup
- [x] Documentation

### Phase 2 (Next)
- [ ] Unit tests (pytest)
- [ ] Integration tests
- [ ] Rate limiting
- [ ] Caching layer (Redis)
- [ ] Prometheus metrics

### Phase 3 (Future)
- [ ] GraphQL API
- [ ] WebSocket real-time updates
- [ ] Search optimization (Elasticsearch)
- [ ] Multi-region deployment
- [ ] CDC (Change Data Capture)

## 📞 Support & Resources

- **Documentation**: `/docs` (Swagger UI)
- **Alternative Docs**: `/redoc` (ReDoc)
- **Health Check**: `/health`
- **Version**: Check `APP_VERSION` in config

## 🏆 Best Practices

### Code Quality
- ✅ Type hints everywhere
- ✅ Docstrings on public functions
- ✅ Structured error handling
- ✅ Logging over print()

### Operations
- ✅ Health checks
- ✅ Graceful shutdown
- ✅ Auto-reconnection
- ✅ Structured logging

### Security
- ✅ No secrets in code
- ✅ Environment-based config
- ✅ Read-only mounts
- ✅ Least privilege principle

## 📝 License

Proprietary - All rights reserved

---

**Versione**: 1.0.0  
**Ultimo Aggiornamento**: 2024  
**Maintainer**: TakeYourTrade Team

