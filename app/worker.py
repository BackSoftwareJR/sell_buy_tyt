"""
Redis event consumer worker.
Listens to listing_events channel and updates Postgres in real-time.
"""
import asyncio
import json
import logging
from typing import Dict, Any
import redis.asyncio as redis
from sqlalchemy import delete, update
from sqlalchemy.dialects.postgresql import insert
from app.config import get_settings
from app.database import AsyncSessionLocal
from app.models import Listing

logger = logging.getLogger(__name__)
settings = get_settings()


class RedisEventConsumer:
    """Redis event consumer for listing updates."""
    
    def __init__(self):
        self.redis_client = None
        self.pubsub = None
        self.running = False
        
    async def connect(self):
        """Establish connection to Redis."""
        try:
            self.redis_client = redis.Redis(
                host=settings.REDIS_HOST,
                port=settings.REDIS_PORT,
                password=settings.REDIS_PASSWORD,
                decode_responses=True,
                socket_keepalive=True,
                socket_connect_timeout=5,
            )
            # Test connection
            await self.redis_client.ping()
            self.pubsub = self.redis_client.pubsub()
            await self.pubsub.subscribe(settings.REDIS_CHANNEL)
            logger.info(f"Connected to Redis and subscribed to {settings.REDIS_CHANNEL}")
            return True
        except Exception as e:
            logger.error(f"Failed to connect to Redis: {e}")
            return False
    
    async def disconnect(self):
        """Close Redis connection."""
        if self.pubsub:
            await self.pubsub.unsubscribe(settings.REDIS_CHANNEL)
            await self.pubsub.close()
        if self.redis_client:
            await self.redis_client.close()
        logger.info("Disconnected from Redis")
    
    async def handle_insert(self, data: Dict[str, Any]):
        """Handle INSERT event."""
        async with AsyncSessionLocal() as session:
            try:
                # Use PostgreSQL's INSERT ... ON CONFLICT for upsert behavior
                stmt = insert(Listing).values(
                    id=data.get('id'),
                    user_id=data.get('user_id'),
                    printing_id=data.get('printing_id'),
                    price=data.get('price'),
                    quantity=data.get('quantity', 1),
                    condition=data.get('condition', 'NEAR_MINT'),
                    is_foil=data.get('is_foil', False),
                    is_signed=data.get('is_signed', False),
                    is_altered=data.get('is_altered', False),
                    is_first_edition=data.get('is_first_edition', False),
                    is_visible=data.get('is_visible', True),
                    is_active=data.get('is_active', True),
                    source_collection_id=data.get('source_collection_id'),
                    notes=data.get('notes'),
                    created_at=data.get('created_at'),
                    updated_at=data.get('updated_at'),
                ).on_conflict_do_update(
                    index_elements=['id'],
                    set_=dict(
                        user_id=data.get('user_id'),
                        printing_id=data.get('printing_id'),
                        price=data.get('price'),
                        quantity=data.get('quantity', 1),
                        condition=data.get('condition', 'NEAR_MINT'),
                        is_foil=data.get('is_foil', False),
                        is_signed=data.get('is_signed', False),
                        is_altered=data.get('is_altered', False),
                        is_first_edition=data.get('is_first_edition', False),
                        is_visible=data.get('is_visible', True),
                        is_active=data.get('is_active', True),
                        source_collection_id=data.get('source_collection_id'),
                        notes=data.get('notes'),
                        updated_at=data.get('updated_at'),
                    )
                )
                await session.execute(stmt)
                await session.commit()
                logger.debug(f"Inserted/Updated listing {data.get('id')}")
            except Exception as e:
                await session.rollback()
                logger.error(f"Error handling INSERT: {e}")
                raise
    
    async def handle_update(self, data: Dict[str, Any]):
        """Handle UPDATE event."""
        async with AsyncSessionLocal() as session:
            try:
                listing_id = data.get('id')
                if not listing_id:
                    logger.warning("UPDATE event missing 'id' field")
                    return
                
                # Build update dict excluding None values and 'id'
                update_data = {k: v for k, v in data.items() if v is not None and k != 'id'}
                
                if not update_data:
                    logger.warning(f"No data to update for listing {listing_id}")
                    return
                
                stmt = update(Listing).where(Listing.id == listing_id).values(**update_data)
                result = await session.execute(stmt)
                await session.commit()
                logger.debug(f"Updated listing {listing_id}, rows affected: {result.rowcount}")
            except Exception as e:
                await session.rollback()
                logger.error(f"Error handling UPDATE: {e}")
                raise
    
    async def handle_delete(self, data: Dict[str, Any]):
        """Handle DELETE event."""
        async with AsyncSessionLocal() as session:
            try:
                listing_id = data.get('id')
                if not listing_id:
                    logger.warning("DELETE event missing 'id' field")
                    return
                
                stmt = delete(Listing).where(Listing.id == listing_id)
                result = await session.execute(stmt)
                await session.commit()
                logger.debug(f"Deleted listing {listing_id}, rows affected: {result.rowcount}")
            except Exception as e:
                await session.rollback()
                logger.error(f"Error handling DELETE: {e}")
                raise
    
    async def process_message(self, message: Dict[str, Any]):
        """Process a single message from Redis."""
        try:
            if message['type'] != 'message':
                return
            
            data = json.loads(message['data'])
            event_type = data.get('event_type', '').upper()
            payload = data.get('data', {})
            
            logger.debug(f"Processing event: {event_type} for listing {payload.get('id')}")
            
            if event_type == 'INSERT':
                await self.handle_insert(payload)
            elif event_type == 'UPDATE':
                await self.handle_update(payload)
            elif event_type == 'DELETE':
                await self.handle_delete(payload)
            else:
                logger.warning(f"Unknown event type: {event_type}")
                
        except json.JSONDecodeError as e:
            logger.error(f"Failed to decode message: {e}")
        except Exception as e:
            logger.error(f"Error processing message: {e}")
    
    async def consume_events(self):
        """
        Main event consumption loop.
        Handles automatic reconnection on failures.
        """
        self.running = True
        reconnect_delay = 1  # Start with 1 second delay
        max_reconnect_delay = 60  # Max 60 seconds between retries
        
        while self.running:
            try:
                # Connect to Redis
                if not await self.connect():
                    logger.warning(f"Retrying connection in {reconnect_delay} seconds...")
                    await asyncio.sleep(reconnect_delay)
                    reconnect_delay = min(reconnect_delay * 2, max_reconnect_delay)
                    continue
                
                # Reset reconnect delay on successful connection
                reconnect_delay = 1
                
                # Listen for messages
                logger.info("Starting to listen for events...")
                async for message in self.pubsub.listen():
                    if not self.running:
                        break
                    await self.process_message(message)
                    
            except asyncio.CancelledError:
                logger.info("Consumer task cancelled")
                break
            except Exception as e:
                logger.error(f"Error in consume loop: {e}")
                await self.disconnect()
                logger.warning(f"Reconnecting in {reconnect_delay} seconds...")
                await asyncio.sleep(reconnect_delay)
                reconnect_delay = min(reconnect_delay * 2, max_reconnect_delay)
        
        await self.disconnect()
        logger.info("Consumer stopped")
    
    async def stop(self):
        """Stop the consumer."""
        self.running = False
        await self.disconnect()


# Global consumer instance
consumer = RedisEventConsumer()


async def start_consumer():
    """Start the Redis event consumer."""
    await consumer.consume_events()


async def stop_consumer():
    """Stop the Redis event consumer."""
    await consumer.stop()

