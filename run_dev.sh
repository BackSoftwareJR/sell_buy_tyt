#!/bin/bash
# Script per avviare il servizio in modalità sviluppo

# Colori per output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

echo -e "${GREEN}=== Starting Sales Service (Development Mode) ===${NC}"

# Verifica che .env esista
if [ ! -f .env ]; then
    echo -e "${YELLOW}Warning: .env file not found${NC}"
    echo -e "Creating .env from .env.example..."
    if [ -f .env.example ]; then
        cp .env.example .env
        echo -e "${GREEN}✓ .env created. Please edit it with your configuration.${NC}"
    else
        echo -e "${RED}✗ .env.example not found${NC}"
        exit 1
    fi
fi

# Verifica che i requirements siano installati
if ! python -c "import fastapi" 2>/dev/null; then
    echo -e "${YELLOW}Installing dependencies...${NC}"
    pip install -r requirements.txt
fi

# Avvia il servizio
echo -e "${GREEN}Starting FastAPI server...${NC}"
export DEBUG=True
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000 --log-level info

