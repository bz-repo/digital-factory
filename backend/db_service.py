import uuid
from datetime import datetime, timezone
from typing import Optional
from sqlalchemy import Column, String, DateTime, Boolean
from sqlalchemy.orm import declarative_base
from config import SessionLocal, engine, get_logger

logger = get_logger(__name__)
Base = declarative_base()

# Broker Name und Adresse sowie MQTT Logindaten speichern:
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

# -------------------------------------------

# Speicherung der ausgewählten OPC UA Knoten:
class OpcuaSelectedNode(Base):
    __tablename__ = "opcua_selected_nodes"

    id = Column(String, primary_key=True)
    connection_id = Column(String, nullable=False)
    node_id = Column(String, nullable=False)
    node_name = Column(String, nullable=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

def get_broker_connection(connection_id: str) -> Optional[BrokerConnection]:
    db = SessionLocal()
    try:
        return db.query(BrokerConnection).filter(BrokerConnection.id == connection_id).first()
    finally:
        db.close()

def save_selected_opcua_nodes(connection_id: str, nodes: list[dict]) -> int:
    db = SessionLocal()
    try:
        # Optional: Vorherige Auswahl für diese Verbindung löschen (Überschreiben)
        db.query(OpcuaSelectedNode).filter(OpcuaSelectedNode.connection_id == connection_id).delete()
        
        count = 0
        for item in nodes:
            record = OpcuaSelectedNode(
                id=str(uuid.uuid4()),
                connection_id=connection_id,
                node_id=item["node_id"],
                node_name=item.get("node_name")
            )
            db.add(record)
            count += 1
            
        db.commit()
        logger.info(f"{count} OPC UA Variablen für Connection ID {connection_id} in DB gespeichert.")
        return count
    except Exception as e:
        db.rollback()
        logger.error(f"Fehler beim Speichern der OPC UA Nodes: {e}")
        raise e
    finally:
        db.close()

# -------------------------------------------

# Lädt OPC UA Verbindungen mit ausgewählten Knoten für Live-Verarbeitung
def get_active_opcua_connections_with_nodes():
    db = SessionLocal()
    try:
        connections = db.query(BrokerConnection).filter(
            BrokerConnection.is_active == True,
            BrokerConnection.protocol == "OPCUA"
        ).all()
        
        result = []
        for conn in connections:
            nodes = db.query(OpcuaSelectedNode).filter(
                OpcuaSelectedNode.connection_id == conn.id
            ).all()
            
            if nodes:
                result.append({
                    "connection_id": conn.id,
                    "name": conn.name,
                    "broker_url": conn.broker_url,
                    "nodes": [{"node_id": n.node_id, "node_name": n.node_name} for n in nodes]
                })
        return result
    finally:
        db.close()