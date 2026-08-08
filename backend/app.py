from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import Body, FastAPI, Request
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from config import get_logger, test_connection

import os
from dotenv import load_dotenv

load_dotenv()

logger = get_logger(__name__)

async def lifespan(app: FastAPI):
    if os.getenv("db_active") == "true":
        logger.info("Anwendung startet. Datenbankverbindung wird geprüft...")
        test_connection()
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

# API Endpoints:
class BrokerPayload(BaseModel):
    broker_url: str

@app.post("/api/post/broker-url")
def receive_broker_url(payload: BrokerPayload):
    logger.info(f"Broker Adresse empfangen: {payload.broker_url}")
    return {"status": "success", "url": payload.broker_url}

# uvicorn app:app --host 10.0.0.2 --port 8000 --reload
# pkill -f uvicorn
# Prüfen: pgrep -f uvicorn ODER ps aux | grep uvicorn

"""
Für die Broker Adressen und Sensordaten Verarbeitung:

1. API-KONFIGURATION: Dynamisches Abrufen der Broker-IPs, Topics & Node-IDs
-> Bibliotheken: requests (synchron) oder httpx (asynchron)
2. PROTOKOLL-VERBINDUNG: Auslesen der Live-Sensordaten vom Broker/Server
-> MQTT: paho-mqtt
-> OPC UA: asyncua
3. DATENBEREINIGUNG & SCHEMAPRÜFUNG: Ungültige Werte, Ausreißer & JSON-Fehler filtern
-> Schema-Validierung: pydantic
-> Rausch- & Signalfilterung: numpy oder pandas
4. SPEICHERUNG: Nur relevante/gefilterte Kernwerte in die Datenbank schreiben
-> Time-Series (z. B. InfluxDB): influxdb-client
-> SQL / TimescaleDB: psycopg2-binary oder sqlalchemy
5. ASYNCHRONE ABLAUFSTEUERUNG: Hauptschleife für dauerhaften Datenempfang
-> Bibliotheken: asyncio (Python-Standard) oder apscheduler (für zeitgesteuerte API-Re-Syncs)
"""