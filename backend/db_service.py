import os
import uuid
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import Column, String, DateTime, Boolean, select
from sqlalchemy.orm import declarative_base
from cryptography.fernet import Fernet
from dotenv import load_dotenv

from config import AsyncSessionLocal, async_engine, get_logger

load_dotenv()

logger = get_logger(__name__)
Base = declarative_base()

ENCRYPTION_KEY = os.getenv("SECRET_ENCRYPTION_KEY")
cipher_suite = Fernet(ENCRYPTION_KEY.encode()) if ENCRYPTION_KEY else None

if not cipher_suite:
    logger.warning("SECRET_ENCRYPTION_KEY fehlt! Passwörter werden unverschlüsselt gespeichert.")

# -------------------------------------------

# Datenbank-Modelle:
class BrokerConnection(Base):
    __tablename__ = "broker_connections"

    id = Column(String, primary_key=True)
    name = Column(String, nullable=False)
    broker_url = Column(String, nullable=False)
    
    protocol = Column(String, nullable=False, default="UNKNOWN")
    mqtt_topic = Column(String, nullable=True)
    mqtt_username = Column(String, nullable=True)
    mqtt_password = Column(String, nullable=True) 
    
    is_active = Column(Boolean, nullable=False, default=True)
    status = Column(String, nullable=False, default="configured")
    
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

class OpcuaSelectedNode(Base):
    __tablename__ = "opcua_selected_nodes"

    id = Column(String, primary_key=True)
    connection_id = Column(String, nullable=False)
    node_id = Column(String, nullable=False)
    node_name = Column(String, nullable=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

# -------------------------------------------

async def init_db():
    try:
        async with async_engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        logger.info("Datenbank-Tabellen wurden erfolgreich initialisiert/geprüft.")
    except Exception as e:
        logger.error(f"Fehler bei der Tabellen-Initialisierung: {e}")
        raise e

# Wird über docker-compose.yml aufgerufen

# -------------------------------------------

# Lädt Broker-Verbindung, um Verbindung mit SPS herzustellen, um Variablenbaum auszulesen:
async def get_broker_connection(connection_id: str) -> Optional[BrokerConnection]:
    async with AsyncSessionLocal() as db:
        result = await db.execute(
            select(BrokerConnection).filter(BrokerConnection.id == connection_id)
        )
        connection = result.scalars().first()
        
        if connection and connection.mqtt_password and cipher_suite:
            try:
                connection.mqtt_password = cipher_suite.decrypt(connection.mqtt_password.encode()).decode()
            except Exception as e:
                logger.error(f"Fehler beim Entschlüsseln des Passworts für {connection_id}: {e}")
                
        return connection

# -------------------------------------------

# Lädt OPC UA Verbindungen mit ausgewählten Knoten für Live-Verarbeitung
async def get_active_opcua_connections_with_nodes():
    async with AsyncSessionLocal() as db:
        stmt = (
            select(BrokerConnection, OpcuaSelectedNode)
            .join(OpcuaSelectedNode, BrokerConnection.id == OpcuaSelectedNode.connection_id)
            .filter(
                BrokerConnection.is_active == True,
                BrokerConnection.protocol == "OPCUA"
            )
        )
        result = await db.execute(stmt)
        
        connections_dict = {}
        for conn, node in result.all():
            if conn.id not in connections_dict:
                connections_dict[conn.id] = {
                    "connection_id": conn.id,
                    "name": conn.name,
                    "broker_url": conn.broker_url,
                    "nodes": []
                }
            connections_dict[conn.id]["nodes"].append({
                "node_id": node.node_id,
                "node_name": node.node_name
            })
            
        return list(connections_dict.values())

# -------------------------------------------

# Broker-Daten und Variablen von Redis in DB speichern:
async def save_full_connection_with_nodes(broker_info: dict, nodes: list[dict]) -> int:
    encrypted_pw = broker_info.get("mqtt_password")
    if encrypted_pw and cipher_suite:
        encrypted_pw = cipher_suite.encrypt(encrypted_pw.encode()).decode()

    async with AsyncSessionLocal() as db:
        try:
            conn = BrokerConnection(
                id=broker_info["connection_id"],
                name=broker_info["broker_name"],
                broker_url=broker_info["broker_url"],
                protocol=broker_info["protocol"],
                mqtt_topic=broker_info.get("mqtt_topic"),
                mqtt_username=broker_info.get("mqtt_username"),
                mqtt_password=encrypted_pw,
                is_active=True,
                status="configured"
            )
            db.add(conn)

            count = 0
            for item in nodes:
                record = OpcuaSelectedNode(
                    id=str(uuid.uuid4()),
                    connection_id=broker_info["connection_id"],
                    node_id=item["node_id"],
                    node_name=item.get("node_name")
                )
                db.add(record)
                count += 1

            await db.commit()
            logger.info(f"Verbindung '{conn.name}' mit {count} Variablen erfolgreich in PostgreSQL gespeichert.")
            return count
        except Exception as e:
            await db.rollback()
            logger.error(f"Fehler beim Speichern der Verbindung inkl. Nodes: {e}")
            raise e