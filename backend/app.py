import os
import uuid
import json
import io
import zipfile
from urllib.parse import urlparse
from typing import Optional
from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI, Request, HTTPException, Query, Response
from fastapi.responses import FileResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
import redis.asyncio as aioredis

from config import get_logger, test_connection, async_engine
import db_service
from data_setup import (
    browse_opcua_nodes_recursive, get_secure_opcua_client, discover_opcua_endpoints,
    CERT_FILE, KEY_FILE, generate_user_cert, get_user_certificate_paths, generate_self_signed_cert,
    get_cert_bytes_der, check_tcp_reachability
)

from dotenv import load_dotenv

load_dotenv()
logger = get_logger(__name__)

REDIS_URL = os.getenv("REDIS_URL", "redis://redis:6379/0")
redis_client: aioredis.Redis = None

# -------------------------------------------------------------------

@asynccontextmanager
async def lifespan(app: FastAPI):
    global redis_client
    
    generate_self_signed_cert(CERT_FILE, KEY_FILE)
    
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

# -------------------------------------------------------------------

# Frontend Jinja2 Setup:
BASE_DIR = Path(__file__).resolve().parent
TEMPLATES_DIR = BASE_DIR.parent / "templates"
STATIC_DIR = BASE_DIR.parent / "static"

templates = Jinja2Templates(directory=TEMPLATES_DIR)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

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

# -------------------------------------------------------------------

# Schemas:
class BrokerPayload(BaseModel):
    broker_url: str = Field(..., min_length=1, description="OPC UA oder MQTT Broker URL")
    broker_name: str = Field(..., min_length=1, description="Name der SPS oder Maschine")
    protocol: str = Field(default="UNKNOWN", description="Protokolltyp (z. B. MQTT, OPCUA)")
    mqtt_topic: Optional[str] = Field(None, description="Topic zum Abonnieren (nur bei MQTT)")
    mqtt_username: Optional[str] = Field(None, description="Benutzername für Authentifizierung")
    mqtt_password: Optional[str] = Field(None, description="Passwort für Authentifizierung")
    auth_mode: Optional[str] = Field("anonymous", description="OPC UA Authentifizierungsmodus")
    auth_username: Optional[str] = Field(None, description="OPC UA Username")
    auth_password: Optional[str] = Field(None, description="OPC UA Passwort")
    security_policy: Optional[str] = Field(None, description="OPC UA Security Policy")
    endpoint_url: Optional[str] = Field(None, description="Tatsächlicher OPC UA Endpoint")
    security_policy_uri: Optional[str] = Field(None, description="OPC UA Security Policy URI")
    security_mode: Optional[str] = Field(None, description="OPC UA Security Mode")

class OpcuaSecurityPayload(BaseModel):
    connection_id: str
    endpoint_url: str
    security_policy: str
    security_policy_uri: str
    security_mode: str
    auth_mode: str
    auth_username: Optional[str] = None
    auth_password: Optional[str] = None

class OpcuaNodeItem(BaseModel):
    node_id: str
    node_name: Optional[str] = None

class OpcuaSelectionPayload(BaseModel):
    connection_id: str
    selected_nodes: list[OpcuaNodeItem]

# -------------------------------------------------------------------

# API Endpoints:
@app.post("/api/broker-data")
async def receive_broker_data(payload: BrokerPayload):
    connection_id = str(uuid.uuid4())
    
    logger.info(
        f"Neue Konfiguration empfangen | ID: {connection_id} | "
        f"Name: '{payload.broker_name}' | URL: '{payload.broker_url}' | "
        f"Protokoll: '{payload.protocol}'"
    )

    is_reachable = True
    if payload.protocol == "OPCUA":
        is_reachable = await check_tcp_reachability(payload.broker_url)

    temp_data = payload.model_dump()
    temp_data["connection_id"] = connection_id
    temp_data["reachable"] = is_reachable
    
    user_certificate_available = False

    await redis_client.setex(
        f"temp_broker:{connection_id}", 
        1800, 
        json.dumps(temp_data)
    )

    return {
        "status": "success",
        "id": connection_id,
        "name": payload.broker_name,
        "url": payload.broker_url,
        "protocol": payload.protocol,
        "auth_mode": payload.auth_mode,
        "reachable": is_reachable,
        "user_certificate_available": user_certificate_available,
        "message": "Konfiguration temporär erfasst (gültig für 30 Minuten)."
    }

@app.get("/api/opcua-endpoints/{connection_id}")
async def get_opcua_endpoints(connection_id: str):
    raw_data = await redis_client.get(f"temp_broker:{connection_id}")
    if not raw_data:
        raise HTTPException(status_code=404, detail="Verbindung nicht gefunden.")
    
    conn_data = json.loads(raw_data)

    if conn_data.get("protocol") != "OPCUA":
        raise HTTPException(status_code=400, detail="Keine OPC UA Verbindung.")

    if conn_data.get("reachable") is False:
        raise HTTPException(
            status_code=400,
            detail="Der OPC-UA Server ist per TCP nicht erreichbar. Bitte IP-Adresse, Port und Netzwerkverbindung prüfen."
        )
    
    try:
        endpoints = await discover_opcua_endpoints(conn_data["broker_url"])
        await redis_client.setex(f"temp_endpoints:{connection_id}", 1800, json.dumps(endpoints))
        return {"status": "success", "connection_id": connection_id, "endpoints": endpoints}
    except Exception as e:
        logger.error(f"Endpoint Discovery Error: {e}")
        raise HTTPException(status_code=500, detail=f"Fehler bei Endpoint Discovery: {e}")

@app.post("/api/opcua-security-selection")
async def save_opcua_security_selection(payload: OpcuaSecurityPayload):
    conn_raw = await redis_client.get(f"temp_broker:{payload.connection_id}")
    ep_raw = await redis_client.get(f"temp_endpoints:{payload.connection_id}")
    
    if not conn_raw or not ep_raw:
        raise HTTPException(status_code=400, detail="Sitzung abgelaufen.")
        
    conn_data = json.loads(conn_raw)
    endpoints = json.loads(ep_raw)
    
    valid = False
    for ep in endpoints:
        if (ep["endpoint_url"] == payload.endpoint_url and 
            ep["security_policy_uri"] == payload.security_policy_uri and 
            ep["security_mode"] == payload.security_mode):
            if payload.auth_mode in ep["auth_modes"]:
                valid = True
                break
                
    if not valid:
        raise HTTPException(status_code=400, detail="Sicherheitskonfiguration ungültig oder vom Server nicht unterstützt.")
        
    orig_url = conn_data.get("broker_url", "")
    orig_host = urlparse(orig_url).hostname
    ep_parsed = urlparse(payload.endpoint_url)
    ep_host = ep_parsed.hostname

    if orig_host and ep_host and ep_host != orig_host:
        port = ep_parsed.port or urlparse(orig_url).port or 4840
        conn_data["endpoint_url"] = f"{ep_parsed.scheme}://{orig_host}:{port}{ep_parsed.path}"
    else:
        conn_data["endpoint_url"] = payload.endpoint_url

    conn_data["security_policy"] = payload.security_policy
    conn_data["security_policy_uri"] = payload.security_policy_uri
    conn_data["security_mode"] = payload.security_mode
    conn_data["auth_mode"] = payload.auth_mode
    conn_data["auth_username"] = payload.auth_username
    conn_data["auth_password"] = payload.auth_password
    
    if payload.auth_mode == "certificate":
        generate_user_cert(payload.connection_id)
        conn_data["user_certificate_available"] = True
        
    await redis_client.setex(f"temp_broker:{payload.connection_id}", 1800, json.dumps(conn_data))
    
    return {"status": "success", "message": "OPC UA Sicherheitskonfiguration gespeichert."}

@app.get("/api/opcua/client-certificate/download")
async def download_client_certificate(format: str = Query("der", enum=["der", "pem", "zip"])):
    if not CERT_FILE.exists():
        raise HTTPException(status_code=404, detail="Zertifikat wurde noch nicht generiert.")
    
    if format == "pem":
        return FileResponse(
            path=CERT_FILE, 
            filename="backend_cert.pem", 
            media_type="application/x-pem-file"
        )

    elif format == "der":
        try:
            der_bytes = get_cert_bytes_der(CERT_FILE)
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Fehler bei DER-Konvertierung: {e}")
        return Response(
            content=der_bytes,
            media_type="application/x-x509-ca-cert",
            headers={"Content-Disposition": "attachment; filename=backend_cert.der"}
        )

    elif format == "zip":
        try:
            der_bytes = get_cert_bytes_der(CERT_FILE)
            pem_bytes = CERT_FILE.read_bytes()

            zip_buffer = io.BytesIO()
            with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zip_file:
                zip_file.writestr("backend_cert.der", der_bytes)
                zip_file.writestr("backend_cert.pem", pem_bytes)

            zip_buffer.seek(0)
            return Response(
                content=zip_buffer.getvalue(),
                media_type="application/zip",
                headers={"Content-Disposition": "attachment; filename=backend_cert.zip"}
            )
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Fehler beim Erstellen des ZIP-Archivs: {e}")


@app.get("/api/opcua/user-certificate/{connection_id}/download")
async def download_user_certificate(connection_id: str, format: str = Query("der", enum=["der", "pem", "zip"])):
    raw_data = await redis_client.get(f"temp_broker:{connection_id}")
    auth_mode = None
    
    if raw_data:
        auth_mode = json.loads(raw_data).get("auth_mode")
    else:
        if os.getenv("db_active") == "true":
            conn_data = await db_service.get_broker_connection(connection_id)
            if conn_data:
                auth_mode = conn_data.auth_mode
                
    if auth_mode != "certificate":
        raise HTTPException(status_code=404, detail="Kein User-Zertifikat für diese Verbindung (falscher Auth-Modus).")
        
    cert_path, _ = get_user_certificate_paths(connection_id)
    if not cert_path.exists():
        raise HTTPException(status_code=404, detail="Das öffentliche User-Zertifikat wurde nicht gefunden.")
        
    if format == "pem":
        return FileResponse(
            path=cert_path, 
            filename=f"user_{connection_id}_cert.pem", 
            media_type="application/x-pem-file"
        )

    elif format == "der":
        try:
            der_bytes = get_cert_bytes_der(cert_path)
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Fehler bei DER-Konvertierung: {e}")
        return Response(
            content=der_bytes,
            media_type="application/x-x509-ca-cert",
            headers={"Content-Disposition": f"attachment; filename=user_{connection_id}_cert.der"}
        )

    elif format == "zip":
        try:
            der_bytes = get_cert_bytes_der(cert_path)
            pem_bytes = cert_path.read_bytes()

            zip_buffer = io.BytesIO()
            with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zip_file:
                zip_file.writestr(f"user_{connection_id}_cert.der", der_bytes)
                zip_file.writestr(f"user_{connection_id}_cert.pem", pem_bytes)

            zip_buffer.seek(0)
            return Response(
                content=zip_buffer.getvalue(),
                media_type="application/zip",
                headers={"Content-Disposition": f"attachment; filename=user_{connection_id}_cert.zip"}
            )
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Fehler beim Erstellen des ZIP-Archivs: {e}")

@app.get("/api/opcua-nodes/{connection_id}")
async def get_opcua_nodes(connection_id: str):
    raw_data = await redis_client.get(f"temp_broker:{connection_id}")
    
    if not raw_data:
        raise HTTPException(status_code=404, detail="Verbindung nicht gefunden oder abgelaufen.")

    conn_data = json.loads(raw_data)
    broker_url = conn_data.get("endpoint_url") or conn_data["broker_url"]

    protocol = conn_data["protocol"]
    auth_mode = conn_data.get("auth_mode", "anonymous")
    username = conn_data.get("auth_username") or conn_data.get("mqtt_username")
    password = conn_data.get("auth_password") or conn_data.get("mqtt_password")
    security_policy = conn_data.get("security_policy", "None")
    security_policy_uri = conn_data.get("security_policy_uri")
    security_mode = conn_data.get("security_mode")

    if protocol != "OPCUA":
        raise HTTPException(status_code=400, detail="Diese Verbindung nutzt kein OPC UA Protokoll.")

    client = None
    try:
        client = await get_secure_opcua_client(
            url=broker_url, 
            auth_mode=auth_mode,
            user=username, 
            password=password, 
            connection_id=connection_id,
            security_policy=security_policy,
            security_policy_uri=security_policy_uri,
            security_mode=security_mode,
            timeout=5
        )

        objects_node = client.get_objects_node()
        nodes_tree = await browse_opcua_nodes_recursive(objects_node, max_depth=3)

        return {"status": "success", "connection_id": connection_id, "nodes": nodes_tree}

    except RuntimeError as e:
        logger.error(f"OPC UA Fehler für {connection_id}: {e}")
        raise HTTPException(status_code=400, detail=str(e))

    except Exception as e:
        logger.exception(f"Unerwarteter Fehler für ID {connection_id}")
        msg = str(e) if str(e).strip() else f"Systemfehler: {type(e).__name__}"
        raise HTTPException(status_code=500, detail=f"OPC UA Fehler: {msg}")

    finally:
        if client:
            try:
                await client.disconnect()
            except Exception:
                pass

@app.post("/api/opcua-selection")
async def save_opcua_selection(payload: OpcuaSelectionPayload):
    raw_data = await redis_client.get(f"temp_broker:{payload.connection_id}")
    
    if not raw_data:
        raise HTTPException(status_code=400, detail="Sitzung abgelaufen oder ungültig. Bitte richten Sie die Maschine neu ein.")
    
    broker_info = json.loads(raw_data)

    if os.getenv("db_active") == "true":
        try:
            saved_count = await db_service.save_full_connection_with_nodes(
                broker_info=broker_info,
                nodes=[node.model_dump() for node in payload.selected_nodes]
            )
            
            await redis_client.delete(f"temp_broker:{payload.connection_id}")
            
            await redis_client.publish("opcua_config_reload", "reload")
            
            return {
                "status": "success",
                "message": "SPS-Verbindung und Variablen erfolgreich eingerichtet!",
                "saved_count": saved_count
            }
        except Exception as e:
            logger.error(f"Fehler beim finalen Speichern: {e}")
            raise HTTPException(status_code=500, detail="Fehler beim Speichern in der Datenbank.")

    return {"status": "success", "message": "Debug-Modus: Auswahl empfangen", "saved_count": len(payload.selected_nodes)}

@app.delete("/api/broker-data/{connection_id}")
async def cancel_broker_setup(connection_id: str):
    raw_data = await redis_client.get(f"temp_broker:{connection_id}")
    if raw_data:
        config = json.loads(raw_data)
        if config.get("protocol") == "OPCUA" and config.get("auth_mode") == "certificate":
            cert_path, key_path = get_user_certificate_paths(connection_id)
            if cert_path.exists(): cert_path.unlink()
            if key_path.exists(): key_path.unlink()
        await redis_client.delete(f"temp_broker:{connection_id}")
        
    return {"status": "success", "message": "Einrichtung abgebrochen."}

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

@app.delete("/api/opcua-connections/{connection_id}")
async def delete_opcua_connection(connection_id: str):
    if os.getenv("db_active") == "true":
        try:
            deleted = await db_service.delete_broker_connection_and_nodes(connection_id)
            if not deleted:
                raise HTTPException(status_code=404, detail="Verbindung nicht gefunden.")
        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"DB-Fehler beim Löschen: {e}")

    await redis_client.publish("opcua_config_reload", "reload")

    try:
        live_keys = [key async for key in redis_client.scan_iter(f"opcua:live:{connection_id}:*")]
        if live_keys:
            await redis_client.delete(*live_keys)
        await redis_client.delete(f"temp_broker:{connection_id}")
        await redis_client.delete(f"temp_endpoints:{connection_id}")
    except Exception as e:
        logger.warning(f"Fehler beim Bereinigen der Redis-Keys für {connection_id}: {e}")

    cert_path, key_path = get_user_certificate_paths(connection_id)
    if cert_path.exists():
        cert_path.unlink()
    if key_path.exists():
        key_path.unlink()

    return {
        "status": "success",
        "message": f"Verbindung {connection_id} und alle Live-Daten erfolgreich gelöscht."
    }

# For connection over Wireguard from VPS via Docker Swarm IP: uvicorn app:app --host 10.0.0.2 --port 8000 --reload
# For local development: uvicorn app:app --host 0.0.0.0 --port 8000 --reload