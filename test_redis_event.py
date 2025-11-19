"""
Script di test per pubblicare eventi Redis di esempio.
Utile per testare il worker senza il database principale.
"""
import redis
import json
import sys
from datetime import datetime


def publish_test_event(event_type: str, listing_id: int):
    """Pubblica un evento di test su Redis."""
    
    # Configura connessione Redis
    r = redis.Redis(
        host='localhost',  # Cambia se necessario
        port=6379,
        password='your_password',  # Usa la password corretta
        decode_responses=True
    )
    
    # Dati di esempio
    test_data = {
        "event_type": event_type.upper(),
        "data": {
            "id": listing_id,
            "user_id": 100,
            "printing_id": 200,
            "price": "15.99",
            "quantity": 1,
            "condition": "NEAR_MINT",
            "is_foil": False,
            "is_signed": False,
            "is_altered": False,
            "is_first_edition": False,
            "is_visible": True,
            "is_active": True,
            "source_collection_id": None,
            "notes": "Test listing",
            "created_at": datetime.now().isoformat(),
            "updated_at": None
        }
    }
    
    # Personalizza in base al tipo di evento
    if event_type.upper() == "UPDATE":
        # Per UPDATE, invia solo i campi modificati
        test_data["data"] = {
            "id": listing_id,
            "price": "12.99",
            "quantity": 2,
            "updated_at": datetime.now().isoformat()
        }
    elif event_type.upper() == "DELETE":
        # Per DELETE, invia solo l'ID
        test_data["data"] = {
            "id": listing_id
        }
    
    # Pubblica su Redis
    channel = "listing_events"
    message = json.dumps(test_data)
    
    try:
        subscribers = r.publish(channel, message)
        print(f"✓ Evento {event_type} pubblicato con successo!")
        print(f"  Canale: {channel}")
        print(f"  Subscribers attivi: {subscribers}")
        print(f"  Dati: {json.dumps(test_data, indent=2)}")
        return True
    except redis.RedisError as e:
        print(f"✗ Errore Redis: {e}")
        return False
    except Exception as e:
        print(f"✗ Errore generico: {e}")
        return False


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Uso: python test_redis_event.py <event_type> <listing_id>")
        print("Esempi:")
        print("  python test_redis_event.py INSERT 1")
        print("  python test_redis_event.py UPDATE 1")
        print("  python test_redis_event.py DELETE 1")
        sys.exit(1)
    
    event_type = sys.argv[1]
    listing_id = int(sys.argv[2])
    
    if event_type.upper() not in ["INSERT", "UPDATE", "DELETE"]:
        print("✗ event_type deve essere INSERT, UPDATE o DELETE")
        sys.exit(1)
    
    publish_test_event(event_type, listing_id)

