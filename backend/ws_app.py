import os
from contextlib import asynccontextmanager
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
import redis.asyncio as aioredis

from config import get_logger, test_connection, async_engine

logger = get_logger(__name__)

REDIS_URL = os.getenv("REDIS_URL_LIVE", "redis://redis:6379/3")
redis_client: aioredis.Redis = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    global redis_client
    logger.info("WebSocket-Service startet...")
    
    if os.getenv("db_active") == "true":
        logger.info("Prüfe Datenbankverbindung für WebSocket-Service...")
        await test_connection()
        
    redis_client = aioredis.from_url(REDIS_URL, decode_responses=True)
    
    yield
    
    if redis_client:
        await redis_client.aclose()
        logger.info("Redis verbindung geschossen.")

    if os.getenv("db_active") == "true":
        await async_engine.dispose()
        logger.info("Datenbank-Engine Verbindungspool geschlossen.")

    logger.info("WebSocket-Service wird beendet.")

app = FastAPI(lifespan=lifespan)

@app.websocket("/ws/live-data")
async def websocket_live_data(websocket: WebSocket):
    await websocket.accept()
    pubsub = redis_client.pubsub()
    await pubsub.subscribe("opcua_live_channel")
    
    try:
        async for message in pubsub.listen():
            if message["type"] == "message":
                await websocket.send_text(message["data"])
    except WebSocketDisconnect:
        await pubsub.unsubscribe("opcua_live_channel")
        logger.info("WebSocket Client hat die Verbindung getrennt.")