import os
import uuid
from typing import Optional
from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI, Request, HTTPException
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from asyncua import Client
import redis.asyncio as aioredis

from config import get_logger, test_connection, async_engine
import db_service
from data_setup import browse_opcua_nodes_recursive, get_secure_opcua_client

from dotenv import load_dotenv

load_dotenv()
logger = get_logger(__name__)

REDIS_URL = os.getenv("REDIS_URL", "redis://redis:6379/0")
redis_client: aioredis.Redis = None

async def lifespan(app: FastAPI):
    global redis_client
    
    redis_client = aioredis.from_url(REDIS_URL, decode_responses=True)
    logger.info("Redis verbindung aufgebaut.")

    if os.getenv("db_active") == "true":
        logger.info("Anwendung startet. Datenbankverbindung wird geprüft...")
        await test_connection()
    else:
        logger.info("Datenbankverbindung wird übersprungen (Debug-Modus).")

    yield

    if redis_client:
        await redis_client.aclose()
        logger.info("Redis verbindung geschossen.")

    if os.getenv("db_active") == "true":
        await async_engine.dispose()
        logger.info("Datenbank-Engine Verbindungspool geschlossen.")

    logger.info("Anwendung wird beendet.")

app = FastAPI(lifespan=lifespan)

@app.get("/health")
async def health_check():
    return {"status": "ok"}

BASE_DIR = Path(__file__).resolve().parent
TEMPLATES_DIR = BASE_DIR.parent / "templates"
STATIC_DIR = BASE_DIR.parent / "static"

templates = Jinja2Templates(directory=TEMPLATES_DIR)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

# Frontend Routes:
@app.get("/")
def index(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="index.html", 
        context={"active_page": "index"}
    )

@app.get("/data-setup")
def data_setup(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="data-setup.html", 
        context={"active_page": "data_setup"}
    )

@app.get("/ml-data")
def ml_data(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="ml-data.html", 
        context={"active_page": "ml_data"}
    )

# Schemas:
class BrokerPayload(BaseModel):
    broker_url: str = Field(..., min_length=1, description="OPC UA oder MQTT Broker URL")
    broker_name: str = Field(..., min_length=1, description="Name der SPS oder Maschine")
    protocol: str = Field(default="UNKNOWN", description="Protokolltyp (z. B. MQTT, OPCUA)")
    mqtt_topic: Optional[str] = Field(None, description="Topic zum Abonnieren (nur bei MQTT)")
    mqtt_username: Optional[str] = Field(None, description="Benutzername für Authentifizierung")
    mqtt_password: Optional[str] = Field(None, description="Passwort für Authentifizierung")

class OpcuaNodeItem(BaseModel):
    node_id: str
    node_name: Optional[str] = None

class OpcuaSelectionPayload(BaseModel):
    connection_id: str
    selected_nodes: list[OpcuaNodeItem]

# API Endpoints:
@app.post("/api/broker-data")
async def receive_broker_data(payload: BrokerPayload):
    connection_id = str(uuid.uuid4())
    
    logger.info(
        f"Neue Konfiguration empfangen | ID: {connection_id} | "
        f"Name: '{payload.broker_name}' | URL: '{payload.broker_url}' | "
        f"Protokoll: '{payload.protocol}'"
    )

    if os.getenv("db_active") == "true":
        try:
            await db_service.save_broker_connection(
                connection_id=connection_id,
                name=payload.broker_name,
                broker_url=payload.broker_url,
                protocol=payload.protocol,
                mqtt_topic=payload.mqtt_topic,
                mqtt_username=payload.mqtt_username,
                mqtt_password=payload.mqtt_password
            )
        except Exception as e:
            logger.error(f"Fehler beim Speichern in DB: {e}")
            raise HTTPException(status_code=500, detail="Fehler beim Speichern in der Datenbank.")

    return {
        "status": "success",
        "id": connection_id,
        "name": payload.broker_name,
        "url": payload.broker_url,
        "protocol": payload.protocol,
        "message": "Konfiguration erfolgreich gespeichert."
    }

@app.get("/api/opcua-nodes/{connection_id}")
async def get_opcua_nodes(connection_id: str):
    connection = await db_service.get_broker_connection(connection_id)
    if not connection:
        raise HTTPException(status_code=404, detail="Verbindung nicht in der Datenbank gefunden.")

    if connection.protocol != "OPCUA":
        raise HTTPException(status_code=400, detail="Diese Verbindung ist kein OPC UA Protokoll.")

    try:
        logger.info(f"Starte sicheren OPC UA Verbindungsaufbau: {connection.broker_url}")

        client = await get_secure_opcua_client(
            url=connection.broker_url,
            user=connection.mqtt_username,
            password=connection.mqtt_password
        )

        try:
            objects_node = client.get_objects_node()

            logger.info("Browse Objects gestartet")
            nodes_tree = await browse_opcua_nodes_recursive(
                objects_node,
                max_depth=3
            )

            logger.info("OPC UA Browse erfolgreich")

            return {
                "status": "success",
                "connection_id": connection_id,
                "nodes": nodes_tree
            }
        finally:
            await client.disconnect()

    except Exception as e:
        logger.exception(f"OPC UA Fehler für ID {connection_id} ({connection.broker_url})")
        raise HTTPException(
            status_code=500,
            detail=f"OPC UA Fehler: {str(e)}"
        )

@app.post("/api/opcua-selection")
async def save_opcua_selection(payload: OpcuaSelectionPayload):
    if os.getenv("db_active") == "true":
        try:
            saved_count = await db_service.save_selected_opcua_nodes(
                connection_id=payload.connection_id,
                nodes=[node.model_dump() for node in payload.selected_nodes]
            )
            
            await redis_client.publish("opcua_config_reload", "reload")
            
            return {
                "status": "success",
                "message": "Ausgewählte Variablen erfolgreich gespeichert",
                "saved_count": saved_count
            }
        except Exception as e:
            logger.error(f"Fehler beim Speichern der OPC UA Auswahl: {e}")
            raise HTTPException(status_code=500, detail="Fehler beim Speichern der Variablenauswahl.")

    return {"status": "success", "message": "Debug-Modus: Auswahl empfangen", "saved_count": len(payload.selected_nodes)}

@app.get("/api/active-connections")
async def get_active_connections():
    if os.getenv("db_active") == "true":
        try:
            connections = await db_service.get_active_opcua_connections_with_nodes()
            return {"status": "success", "data": connections}
        except Exception as e:
            logger.error(f"Fehler beim Laden der aktiven Verbindungen: {e}")
            raise HTTPException(status_code=500, detail="Fehler beim Laden der Verbindungen.")
    
    return {"status": "success", "data": []}

# For connection over Wireguard from VPS via Docker Swarm IP: uvicorn app:app --host 10.0.0.2 --port 8000 --reload
# For local development: uvicorn app:app --host 0.0.0.0 --port 8000 --reload