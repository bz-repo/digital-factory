import os
import uuid
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import Column, String, DateTime, Boolean, select, delete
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
    endpoint_url = Column(String, nullable=True)
    
    protocol = Column(String, nullable=False, default="UNKNOWN")
    mqtt_topic = Column(String, nullable=True)
    mqtt_username = Column(String, nullable=True)
    mqtt_password = Column(String, nullable=True) 
    
    auth_mode = Column(String, nullable=False, default="anonymous")
    auth_username = Column(String, nullable=True)
    auth_password = Column(String, nullable=True)
    auth_cert_path = Column(String, nullable=True)
    auth_key_path = Column(String, nullable=True)
    security_policy = Column(String, nullable=True, default="None")
    security_policy_uri = Column(String, nullable=True)
    security_mode = Column(String, nullable=True, default="None")
    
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
        
        if connection and cipher_suite:
            if connection.mqtt_password:
                try:
                    connection.mqtt_password = cipher_suite.decrypt(connection.mqtt_password.encode()).decode()
                except Exception as e:
                    logger.error(f"Fehler beim Entschlüsseln des MQTT-Passworts für {connection_id}: {e}")
            if connection.auth_password:
                try:
                    connection.auth_password = cipher_suite.decrypt(connection.auth_password.encode()).decode()
                except Exception as e:
                    logger.error(f"Fehler beim Entschlüsseln des Auth-Passworts für {connection_id}: {e}")
                    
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
                auth_pw = conn.auth_password
                mqtt_pw = conn.mqtt_password
                if cipher_suite:
                    if auth_pw:
                        try: auth_pw = cipher_suite.decrypt(auth_pw.encode()).decode()
                        except: pass
                    if mqtt_pw:
                        try: mqtt_pw = cipher_suite.decrypt(mqtt_pw.encode()).decode()
                        except: pass
                        
                connections_dict[conn.id] = {
                    "connection_id": conn.id,
                    "name": conn.name,
                    "broker_url": conn.broker_url,
                    "endpoint_url": conn.endpoint_url,
                    "auth_mode": conn.auth_mode,
                    "auth_username": conn.auth_username,
                    "auth_password": auth_pw,
                    "security_policy": conn.security_policy,
                    "security_policy_uri": conn.security_policy_uri,
                    "security_mode": conn.security_mode,
                    "mqtt_username": conn.mqtt_username,
                    "mqtt_password": mqtt_pw,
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
        
    encrypted_auth_pw = broker_info.get("auth_password")
    if encrypted_auth_pw and cipher_suite:
        encrypted_auth_pw = cipher_suite.encrypt(encrypted_auth_pw.encode()).decode()

    async with AsyncSessionLocal() as db:
        try:
            conn = BrokerConnection(
                id=broker_info["connection_id"],
                name=broker_info["broker_name"],
                broker_url=broker_info["broker_url"],
                endpoint_url=broker_info.get("endpoint_url"),
                protocol=broker_info["protocol"],
                mqtt_topic=broker_info.get("mqtt_topic"),
                mqtt_username=broker_info.get("mqtt_username"),
                mqtt_password=encrypted_pw,
                auth_mode=broker_info.get("auth_mode", "anonymous"),
                auth_username=broker_info.get("auth_username"),
                auth_password=encrypted_auth_pw,
                auth_cert_path=None,
                auth_key_path=None,
                security_policy=broker_info.get("security_policy", "None"),
                security_policy_uri=broker_info.get("security_policy_uri"),
                security_mode=broker_info.get("security_mode", "None"),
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

# -------------------------------------------

# Verknpüfte Knoten und Verbindung einer Maschine / SPS löschen:
async def delete_broker_connection_and_nodes(connection_id: str) -> bool:
    async with AsyncSessionLocal() as db:
        try:
            # 1. Zugehörige Variablen / Nodes löschen
            await db.execute(
                delete(OpcuaSelectedNode).filter(OpcuaSelectedNode.connection_id == connection_id)
            )
            # 2. Broker-Verbindungseintrag löschen
            result = await db.execute(
                delete(BrokerConnection).filter(BrokerConnection.id == connection_id)
            )
            await db.commit()
            
            logger.info(f"Verbindung {connection_id} und zugehörige Nodes aus DB gelöscht.")
            return result.rowcount > 0
        except Exception as e:
            await db.rollback()
            logger.error(f"Fehler beim Löschen der Verbindung {connection_id}: {e}")
            raise e