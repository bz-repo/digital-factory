from pathlib import Path
from fastapi import FastAPI, Request
from fastapi.templating import Jinja2Templates

app = FastAPI()

BASE_DIR = Path(__file__).resolve().parent
TEMPLATES_DIR = BASE_DIR.parent / "templates"
templates = Jinja2Templates(directory=TEMPLATES_DIR)

@app.get("/")
def index(request: Request):
    return templates.TemplateResponse(
        name="index.html", 
        context={"request": request, "active_page": "index"}
    )

@app.get("/data-setup")
def data_setup(request: Request):
    return templates.TemplateResponse(
        name="data-setup.html", 
        context={"request": request, "active_page": "data_setup"}
    )

@app.get("/ml-data")
def ml_data(request: Request):
    return templates.TemplateResponse(
        name="ml-data.html", 
        context={"request": request, "active_page": "ml_data"}
    )

# uvicorn app:app --host 0.0.0.0 --port 8000 --reload
# pkill -f uvicorn
# Prüfen: pgrep -f uvicorn ODER ps aux | grep uvicorn