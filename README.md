# Sales Service

Microservizio FastAPI per la gestione del marketplace di carte collezionabili.

## Caratteristiche

- **Sincronizzazione Real-time**: Ascolta eventi Redis e aggiorna Postgres automaticamente
- **API REST Veloci**: Endpoint ottimizzati per query di mercato
- **Architettura Asincrona**: Utilizza SQLAlchemy async per performance ottimali
- **Autenticazione RS256**: Verifica JWT con chiave pubblica
- **Pronto per Produzione**: Gestione errori, logging, health checks

## Architettura

```
┌─────────────┐         ┌─────────────┐
│   Main DB   │──Redis─▶│ Sales Service│
│  (Source)   │ Events  │  (Consumer)  │
└─────────────┘         └─────────────┘
                               │
                               ▼
                        ┌─────────────┐
                        │  Postgres   │
                        │  (Replica)  │
                        └─────────────┘
```

## Struttura File

```
.
├── app/
│   ├── __init__.py
│   ├── config.py           # Configurazione con pydantic-settings
│   ├── database.py         # Setup SQLAlchemy async
│   ├── models.py           # Modello Listing
│   ├── worker.py           # Consumatore Redis
│   ├── main.py             # FastAPI application
│   └── routers/
│       ├── __init__.py
│       └── listings.py     # Endpoint API mercato
├── requirements.txt
├── Dockerfile
├── .env.example
└── README.md
```

## Setup

### 1. Variabili d'Ambiente

Copia `.env.example` in `.env` e configura:

```bash
DATABASE_URL=postgresql+asyncpg://user:password@db:5432/sales_db
REDIS_HOST=redis
REDIS_PASSWORD=your_password
AUTH_PUBLIC_KEY_PATH=/app/keys/public.pem
```

### 2. Installazione Dipendenze

```bash
pip install -r requirements.txt
```

### 3. Avvio in Sviluppo

```bash
uvicorn app.main:app --reload
```

### 4. Build Docker

```bash
docker build -t sales-service:latest .
```

### 5. Esecuzione con Docker

```bash
docker run -d \
  --name sales-service \
  -p 8000:8000 \
  -v $(pwd)/keys:/app/keys:ro \
  --env-file .env \
  sales-service:latest
```

## API Endpoints

### Market Listings

- `GET /api/v1/market/printing/{printing_id}` - Ottieni vendite per una carta
  - Query params: `condition`, `is_foil`, `min_price`, `max_price`, `limit`, `offset`
  
- `GET /api/v1/market/user/{user_id}` - Ottieni vendite di un utente
  - Query params: `is_active`, `limit`, `offset`

- `GET /api/v1/market/listing/{listing_id}` - Dettaglio singola vendita

- `GET /api/v1/market/health` - Health check del servizio

### Global

- `GET /` - Info servizio
- `GET /health` - Health check globale
- `GET /docs` - Documentazione Swagger
- `GET /redoc` - Documentazione ReDoc

## Eventi Redis

Il worker ascolta sul canale `listing_events` e gestisce:

### Formato Messaggio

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
    ...
  }
}
```

### Eventi Supportati

- **INSERT**: Crea o aggiorna (upsert) una vendita
- **UPDATE**: Aggiorna campi specifici di una vendita
- **DELETE**: Rimuove una vendita

## Database Schema

### Tabella: `listings`

| Campo | Tipo | Descrizione |
|-------|------|-------------|
| id | INTEGER | Primary Key |
| user_id | INTEGER | ID venditore (indexed) |
| printing_id | INTEGER | ID stampa carta (indexed) |
| price | NUMERIC(10,2) | Prezzo |
| quantity | INTEGER | Quantità disponibile |
| condition | ENUM | Condizione carta |
| is_foil | BOOLEAN | Carta foil |
| is_signed | BOOLEAN | Carta firmata |
| is_altered | BOOLEAN | Carta alterata |
| is_first_edition | BOOLEAN | Prima edizione |
| is_visible | BOOLEAN | Visibile nel mercato |
| is_active | BOOLEAN | Annuncio attivo |
| source_collection_id | INTEGER | ID collezione sorgente |
| notes | VARCHAR(500) | Note opzionali |
| created_at | DATETIME | Data creazione |
| updated_at | DATETIME | Data ultimo aggiornamento |

### Indici

- `idx_printing_visible` - (printing_id, is_visible, is_active)
- `idx_user_visible` - (user_id, is_visible, is_active)
- `idx_printing_price` - (printing_id, price)

## Logging

Il servizio produce log strutturati:

```
2024-01-15 10:30:00 - app.worker - INFO - Connected to Redis and subscribed to listing_events
2024-01-15 10:30:01 - app.worker - DEBUG - Processing event: INSERT for listing 123
2024-01-15 10:30:01 - app.main - INFO - Starting Sales Service...
```

## Gestione Errori

- **Riconnessione Automatica**: Il worker Redis si riconnette automaticamente in caso di disconnessione
- **Backoff Esponenziale**: Ritenta con delay crescente (1s, 2s, 4s, ... max 60s)
- **Transaction Rollback**: Ogni operazione DB è in transazione con rollback automatico su errore
- **Health Checks**: Endpoint dedicati per monitoring

## Testing

### Test manuale con curl

```bash
# Health check
curl http://localhost:8000/health

# Cerca vendite per carta
curl "http://localhost:8000/api/v1/market/printing/123?limit=10"

# Vendite di un utente
curl "http://localhost:8000/api/v1/market/user/456"

# Singola vendita
curl http://localhost:8000/api/v1/market/listing/789
```

### Test evento Redis

```bash
# Pubblica un evento di test
redis-cli -a your_password PUBLISH listing_events '{
  "event_type": "INSERT",
  "data": {
    "id": 1,
    "user_id": 100,
    "printing_id": 200,
    "price": "15.99",
    "quantity": 1,
    "condition": "NEAR_MINT",
    "is_foil": false,
    "is_visible": true,
    "is_active": true
  }
}'
```

## Performance

- **Query Ottimizzate**: Indici compositi per le query più comuni
- **Connection Pooling**: Pool di connessioni DB configurabile
- **Async I/O**: Tutte le operazioni I/O sono asincrone
- **Paginazione**: Limit/offset su tutti gli endpoint list

## Sicurezza

- Password Redis protetta
- Chiave pubblica RS256 montata in read-only
- CORS configurabile
- SQL injection prevention (SQLAlchemy ORM)

## Monitoraggio

- Health check endpoint: `/health`
- Metrics-ready (aggiungi Prometheus middleware se necessario)
- Structured logging per aggregazione log

## Troubleshooting

### Il servizio non si connette a Redis

```bash
# Verifica che Redis sia raggiungibile
docker exec -it redis redis-cli -a your_password PING

# Controlla i log
docker logs sales-service
```

### Eventi non vengono processati

```bash
# Verifica il worker
docker logs sales-service | grep "Processing event"

# Testa la pubblicazione manuale
redis-cli -a password PUBLISH listing_events '{"event_type":"INSERT","data":{"id":1}}'
```

### Database errors

```bash
# Verifica connessione Postgres
docker exec -it db psql -U user -d sales_db -c "SELECT 1;"

# Controlla le tabelle
docker exec -it db psql -U user -d sales_db -c "\dt"
```

## Sviluppo Futuro

- [ ] Autenticazione JWT completa
- [ ] Rate limiting
- [ ] Caching Redis per query frequenti
- [ ] Metrics Prometheus
- [ ] Tests unitari e integration
- [ ] CI/CD pipeline

## Licenza

Proprietario

