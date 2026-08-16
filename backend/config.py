# Ollama:
from langchain_ollama import OllamaLLM

llm = OllamaLLM(
    base_url="http://localhost:11434",
    model="llama3"
)

# Aufruf: response = llm.invoke("...")

# Oder:
"""
from langchain_ollama import ChatOllama

chat_llm = ChatOllama(
    base_url="http://localhost:11434",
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
    broker="redis://localhost:6379/0",
    backend="redis://localhost:6379/0"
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

# Celery für Chat-Historie:
from langchain_community.chat_message_histories import RedisChatMessageHistory

def get_chat_history(session_id: str):
    return RedisChatMessageHistory(
        session_id=session_id,
        url="redis://localhost:6379/1",
        ttl=86400 # (Chats nach 24h löschen)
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
    return logging.getLogger(name)

# ----------------------------------------------------------

# PostgreSQL:
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

# Format: postgresql://USER:PASSWORD@HOST:PORT/DATABASE
DATABASE_URL = "postgresql://myuser:mypassword@localhost:5432/mydatabase"

engine = create_engine(DATABASE_URL, echo=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def test_connection():
    try:
        with engine.connect() as connection:
            result = connection.execute(text("SELECT 1;"))
            logging.info(f"SQLAlchemy verbindung erfolgreich: {result.scalar()}")
    except Exception as e:
        logging.info(f"Fehler: {e}")
