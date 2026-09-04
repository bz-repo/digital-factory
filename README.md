# Digital Factory

**Building an open-source, on-premises predictive maintenance tool from scratch.**

<br>

<p align="center">
  <img src="plc_simulation/dashboard_overview.PNG" alt="Dashboard Overview" width="700" style="border-radius: 8px; border: 1px solid #d0d7de;">
</p>

<br>

## ROI
Live analysis of machine data to detect early machine failures.
- Reduce machine failure costs
- Better planning of maintenance periods

## Function
1. Setup your OPC UA or MQTT broker adress.
2. Monitor your OPC UA live data (MQTT will be implemented in the future)
3. Extra section to analyse historical data (will be implemented in the future)

## Deployment
Single-file deployment via Docker on your private hardware or VPS.

## Implemented in the future
- ERP connection
- Live alerts
- Analyse live data

## Extra
Pre-setup of asynchronous task management for future functions. LLM interface implementation.

## Structure

```text
.
├── backend/
│   ├── .env
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── app.py
│   ├── ws_app.py
│   ├── data_collector.py
│   ├── config.py
│   ├── db_service.py
│   └── data_setup.py
├── nginx/
│   ├── Dockerfile
│   └── default.conf
├── plc_simulation/
│   ├── FB_SignalSimulator_DECL.st
│   ├── FB_SignalSimulator_IMPL.st
│   ├── PLC_PRG_DECL.st
│   ├── PLC_PRG_IMPL.st
│   ├── Codesys_FB.PNG
│   ├── Codesys_PRG.PNG
│   ├── UaExpert_test.PNG
│   ├── dashboard_overview.PNG
│   └── HOW_IT_WORKS.md
├── static/
│   ├── css/
│   │   └── dashboard.css
│   └── js/
│   │   ├── data-setup-saving.js
│   │   ├── data-setup-select.js
│   │   ├── data-setup-list.js
│   │   ├── main.js
│   │   ├── ml-data.js
│   │   └── ws_app_index.js
├── templates/
│   ├── base.html
│   ├── data-setup.html
│   ├── index.html
│   └── ml-data.html
├── .dockerignore
├── .gitignore
├── docker-compose.yml
├── README.md
└── TO-DO.md
```

## .env variables
```
# ==========================================
# APP CONFIGURATION
# ==========================================
ENVIRONMENT=production (not used yet)
db_active=true
LOG_LEVEL=INFO (not used yet)

# ==========================================
# GUNICORN
# ==========================================
# Adjust to server ressources!
GUNICORN_WORKERS=2
GUNICORN_THREADS=2
GUNICORN_TIMEOUT=120

# ==========================================
# SECURITY
# ==========================================
# Generate: python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
SECRET_ENCRYPTION_KEY=Your_Generated_32_Byte_Base64_Key

# ==========================================
# OPC UA CERTIFICATES
# ==========================================
OPCUA_CERT_PATH=/app/certs/backend_cert.pem
OPCUA_KEY_PATH=/app/certs/backend_key.pem
OPCUA_APP_URI=urn:python:backend:client

# ==========================================
# POSTGRESQL DATABASE
# ==========================================
POSTGRES_USER=df_user
POSTGRES_PASSWORD=Your_Secure_Password
POSTGRES_DB=digital_factory
POSTGRES_HOST=db
POSTGRES_PORT=5432

DATABASE_URL=postgresql+asyncpg://df_user:Your_Secure_Password@db:5432/digital_factory

# ==========================================
# REDIS
# ==========================================
REDIS_HOST=redis
REDIS_PORT=6379
REDIS_URL=redis://redis:6379/0
REDIS_URL_CHAT=redis://redis:6379/2
REDIS_URL_LIVE=redis://redis:6379/3

# ==========================================
# CELERY WORKER
# ==========================================
CELERY_BROKER_URL=redis://redis:6379/1
CELERY_RESULT_BACKEND=redis://redis:6379/1

# ==========================================
# OLLAMA LLM SERVER
# ==========================================
OLLAMA_HOST=http://ollama:11434
OLLAMA_MODEL=llama3
```