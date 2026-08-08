from datetime import datetime, timezone
from sqlalchemy import Column, String, DateTime
from sqlalchemy.orm import declarative_base
from config import SessionLocal, engine, get_logger

logger = get_logger(__name__)
Base = declarative_base()

class BrokerConnection(Base):
    __tablename__ = "broker_connections"

    id = Column(String, primary_key=True)
    name = Column(String, nullable=False)
    broker_url = Column(String, nullable=False)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

def init_db():
    try:
        Base.metadata.create_all(bind=engine)
        logger.info("Datenbank-Tabellen wurden erfolgreich initialisiert/geprüft.")
    except Exception as e:
        logger.error(f"Fehler bei der Tabellen-Initialisierung: {e}")
        raise e

def save_broker_connection(connection_id: str, name: str, broker_url: str):
    db = SessionLocal()
    try:
        new_connection = BrokerConnection(
            id=connection_id,
            name=name,
            broker_url=broker_url
        )
        db.add(new_connection)
        db.commit()
        db.refresh(new_connection)
        logger.info(f"Verbindung in PostgreSQL gespeichert: ID={connection_id}")
        return new_connection
    except Exception as e:
        db.rollback()
        logger.error(f"Fehler beim Speichern in der Datenbank: {e}")
        raise e
    finally:
        db.close()