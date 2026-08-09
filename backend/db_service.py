from datetime import datetime, timezone
from typing import Optional
from sqlalchemy import Column, String, DateTime, Boolean
from sqlalchemy.orm import declarative_base
from config import SessionLocal, engine, get_logger

logger = get_logger(__name__)
Base = declarative_base()

class BrokerConnection(Base):
    __tablename__ = "broker_connections"

    id = Column(String, primary_key=True)
    name = Column(String, nullable=False)
    broker_url = Column(String, nullable=False)
    
    protocol = Column(String, nullable=False, default="UNKNOWN")
    mqtt_topic = Column(String, nullable=True)
    mqtt_username = Column(String, nullable=True)
    mqtt_password = Column(String, nullable=True) # -> noch verschlüsseln encryptisch

    """
    Beispiel Verschlüsselung:

    from cryptography.fernet import Fernet
    import os

    FERNET_KEY = os.getenv("SECRET_ENCRYPTION_KEY") # 32-Byte Key
    cipher_suite = Fernet(FERNET_KEY)

    # Vor dem Speichern:
    
    encrypted_pw = cipher_suite.encrypt(mqtt_password.encode()).decode() if mqtt_password else None
    """
    
    is_active = Column(Boolean, nullable=False, default=True)
    status = Column(String, nullable=False, default="configured")
    
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

def init_db():
    try:
        Base.metadata.create_all(bind=engine)
        logger.info("Datenbank-Tabellen wurden erfolgreich initialisiert/geprüft.")
    except Exception as e:
        logger.error(f"Fehler bei der Tabellen-Initialisierung: {e}")
        raise e

def save_broker_connection(
    connection_id: str, 
    name: str, 
    broker_url: str,
    protocol: str = "UNKNOWN",
    mqtt_topic: Optional[str] = None,
    mqtt_username: Optional[str] = None,
    mqtt_password: Optional[str] = None,
    is_active: bool = True,
    status: str = "configured"
):
    db = SessionLocal()
    try:
        new_connection = BrokerConnection(
            id=connection_id,
            name=name,
            broker_url=broker_url,
            protocol=protocol,
            mqtt_topic=mqtt_topic,
            mqtt_username=mqtt_username,
            mqtt_password=mqtt_password,
            is_active=is_active,
            status=status
        )
        db.add(new_connection)
        db.commit()
        db.refresh(new_connection)
        logger.info(f"Verbindung in PostgreSQL gespeichert: ID={connection_id} ({protocol})")
        return new_connection
    except Exception as e:
        db.rollback()
        logger.error(f"Fehler beim Speichern in der Datenbank: {e}")
        raise e
    finally:
        db.close()