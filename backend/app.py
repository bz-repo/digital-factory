from pathlib import Path
from fastapi import FastAPI, Request
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from fastapi import Body
from pydantic import BaseModel

from config import get_logger

logger = get_logger(__name__)

app = FastAPI()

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