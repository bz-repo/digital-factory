import os
from dotenv import load_dotenv

load_dotenv()

# ----------------------------------------------------------

# Logging:
import logging
import sys

def get_logger(name: str = __name__) -> logging.Logger:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        datefmt='%d-%m-%Y %H:%M:%S',
        handlers=[
            logging.StreamHandler(sys.stdout)
        ]
    )
    logging.getLogger("asyncua").setLevel(logging.WARNING)

    return logging.getLogger(name)

logger = get_logger(__name__)

# ----------------------------------------------------------

# Ollama:
from langchain_ollama import OllamaLLM

llm = OllamaLLM(
    base_url=os.getenv("OLLAMA_HOST", "http://ollama:11434"),
    model=os.getenv("OLLAMA_MODEL", "llama3")
)

# Aufruf: response = llm.invoke("...")

# Oder:
"""
from langchain_ollama import ChatOllama

chat_llm = ChatOllama(
    base_url="http://ollama:11434",
    model="llama3"
)
response = chat_llm.invoke("Hallo!")  # Gibt ein AIMessage-Objekt zurück (response.content für den Text)
"""

# ----------------------------------------------------------

# Celery für Tasks (z.B. OCR) und Ollama Requests:
from celery import Celery

# Celery Setup (Broker & Backend in DB 0):
celery_app = Celery(
    "app_tasks",
    broker=os.getenv("CELERY_BROKER_URL", "redis://redis:6379/1"),
    backend=os.getenv("CELERY_RESULT_BACKEND", "redis://redis:6379/1")
)

celery_app.conf.update(
    task_routes={
        "tasks.process_task": {"queue": "task_queue"},
        "tasks.process_ollama": {"queue": "ollama_queue"},
    }
)

"""
# --- TASK 1: TASK QUEUE ---
@celery_app.task(name="tasks.process_task")
def process_task(path: str):
    ...
    return f"Ergebnis für {path}"

# --- TASK 2: OLLAMA QUEUE ---
@celery_app.task(name="tasks.process_ollama")
def process_ollama(session_id: str, prompt: str):
    history = get_chat_history(session_id)

    response = llm.invoke(prompt)
    
    history.add_user_message(prompt)
    history.add_ai_message(response)
    
    return response
"""

# Redis für Chat-Historie:
from langchain_community.chat_message_histories import RedisChatMessageHistory

def get_chat_history(session_id: str):
    redis_url = os.getenv("REDIS_URL_CHAT", "redis://redis:6379/2")
    
    return RedisChatMessageHistory(
        session_id=session_id,
        url=redis_url,
        ttl=86400
    )

"""
# Beispiel zur Nutzung:
session_id = "user_42_session_1"
history = get_chat_history(session_id)

# Nachricht hinzufügen
history.add_user_message("Hallo!")
history.add_ai_message("Hallo! Wie kann ich dir heute helfen?")

# Gesprächsverlauf auslesen
print(history.messages)
"""

# ----------------------------------------------------------

# PostgreSQL:
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+asyncpg://df_user:Your_Secure_Password@db:5432/digital_factory"
)

async_engine = create_async_engine(DATABASE_URL, echo=True)

AsyncSessionLocal = async_sessionmaker(
    bind=async_engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False
)

async def test_connection():
    try:
        async with async_engine.connect() as connection:
            result = await connection.execute(text("SELECT 1;"))
            logger.info(f"SQLAlchemy verbindung erfolgreich: {result.scalar()}")
    except Exception as e:
        logger.error(f"Fehler bei DB-Verbindungstest: {e}")
