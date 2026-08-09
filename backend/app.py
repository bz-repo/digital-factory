import os
import uuid
from typing import Optional
from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI, Request, HTTPException
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from config import get_logger, test_connection
import db_service

from dotenv import load_dotenv

load_dotenv()
logger = get_logger(__name__)

async def lifespan(app: FastAPI):
    if os.getenv("db_active") == "true":
        logger.info("Anwendung startet. Datenbankverbindung wird geprüft...")
        test_connection()
        db_service.init_db()
    else:
        logger.info("Datenbankverbindung wird übersprungen (Debug-Modus).")

    yield

    logger.info("Anwendung wird beendet.")

app = FastAPI(lifespan=lifespan)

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

# API Endpoints:
@app.post("/api/post/broker-data")
def receive_broker_data(payload: BrokerPayload):
    connection_id = str(uuid.uuid4())
    
    logger.info(
        f"Neue Konfiguration empfangen | ID: {connection_id} | "
        f"Name: '{payload.broker_name}' | URL: '{payload.broker_url}' | "
        f"Protokoll: '{payload.protocol}'"
    )

    if os.getenv("db_active") == "true":
        try:
            db_service.save_broker_connection(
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

# For connection over Wireguard from VPS with Docker Swarm IP: uvicorn app:app --host 10.0.0.2 --port 8000 --reload
# For local development: uvicorn app:app --host 0.0.0.0 --port 8000 --reload
# pkill -f uvicorn
# Prüfen: pgrep -f uvicorn ODER ps aux | grep uvicorn