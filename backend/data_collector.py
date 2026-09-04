import asyncio
import json
import os
from datetime import datetime, timezone
import redis.asyncio as aioredis
from dotenv import load_dotenv

from config import get_logger
import db_service
from data_setup import get_secure_opcua_client

load_dotenv()
logger = get_logger(__name__)

REDIS_URL = os.getenv("REDIS_URL_LIVE", "redis://redis:6379/3")

# --------------------------------------------------------------
# data-collector.py ist ein eigener Hintergrund-Worker (siehe docker-compose.yml)
# - erfasst kontinuierlich Live-Telemetriedaten von konfigurierten OPC UA Servern bzw. SPS-Steuerungen
# - verteilt sie per Redis an das Gesamtsystem
# --------------------------------------------------------------

class OPCUASubscriptionHandler:
    """Empfängt Live-Wertänderungen von OPC UA und pusht sie nach Redis."""
    def __init__(self, connection_id: str, redis_client: aioredis.Redis):
        self.connection_id = connection_id
        self.redis = redis_client

    async def datachange_notification(self, node, val, data):
        node_id_str = node.nodeid.to_string()
        payload = {
            "connection_id": self.connection_id,
            "node_id": node_id_str,
            "value": val,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
        
        payload_json = json.dumps(payload)
        
        cache_key = f"opcua:live:{self.connection_id}:{node_id_str}"
        await self.redis.set(cache_key, payload_json)
        
        await self.redis.publish("opcua_live_channel", payload_json)
        logger.debug(f"Pushed to Redis: {cache_key} -> {val}")

class OPCUAManager:
    """Verwaltet Verbindungen und Subscriptions zu allen aktiven OPC UA Servern."""
    def __init__(self, redis_client: aioredis.Redis):
        self.redis = redis_client
        self.active_tasks = []

    async def start_monitoring(self):
        logger.info("Starte Überwachung der OPC UA Verbindungen...")
        connections = await db_service.get_active_opcua_connections_with_nodes()

        if not connections:
            logger.info("Keine aktiven OPC UA Verbindungen mit Variablen gefunden.")
            return

        for conn in connections:
            task = asyncio.create_task(self._connect_and_subscribe(conn))
            self.active_tasks.append(task)

    async def _connect_and_subscribe(self, conn_data: dict):
        connection_id = conn_data["connection_id"]
        url = conn_data["broker_url"]
        nodes = conn_data["nodes"]
        
        auth_mode = conn_data.get("auth_mode", "anonymous")
        user = conn_data.get("auth_username") or conn_data.get("mqtt_username")
        password = conn_data.get("auth_password") or conn_data.get("mqtt_password")
        security_policy = conn_data.get("security_policy", "None")
        security_policy_uri = conn_data.get("security_policy_uri")
        security_mode = conn_data.get("security_mode", "None")
        
        endpoint_url = conn_data.get("endpoint_url")
        connect_url = endpoint_url if endpoint_url else url

        connection_lost = False

        while True:
            client = None
            try:
                if not connection_lost:
                    logger.info(f"Verbinde sicher mit OPC UA Server '{conn_data['name']}' ({connect_url})...")
                
                client = await get_secure_opcua_client(
                    url=connect_url, 
                    auth_mode=auth_mode,
                    user=user, 
                    password=password,
                    connection_id=connection_id,
                    security_policy=security_policy,
                    security_policy_uri=security_policy_uri,
                    security_mode=security_mode
                )
                
                if connection_lost:
                    logger.info(f"✅ Verbindung zu '{conn_data['name']}' wiederhergestellt!")
                    connection_lost = False

                handler = OPCUASubscriptionHandler(connection_id, self.redis)
                subscription = await client.create_subscription(500, handler)
                
                node_objects = []
                for node_info in nodes:
                    try:
                        node_obj = client.get_node(node_info["node_id"])
                        node_objects.append(node_obj)
                    except Exception as e:
                        logger.error(f"Knoten {node_info['node_id']} konnte nicht aufgelöst werden: {e}")

                if node_objects:
                    await subscription.subscribe_data_change(node_objects)
                    logger.info(f"✅ {len(node_objects)} Variablen abonniert für '{conn_data['name']}'")
                    
                    while True:
                        await asyncio.sleep(5)
                        await client.get_node("i=2259").read_value()

            except asyncio.CancelledError:
                logger.info(f"Überwachung für '{conn_data['name']}' gestoppt.")
                if client:
                    await client.disconnect()
                break
                
            except Exception as e:
                if not connection_lost:
                    logger.error(f"Verbindungsfehler bei '{conn_data['name']}': {e}. Reconnect wird alle 10 Sek. im Hintergrund versucht...")
                    connection_lost = True
                else:
                    logger.debug(f"Reconnect-Versuch für '{conn_data['name']}' weiterhin fehlgeschlagen: {e}")

                if client:
                    try:
                        await client.disconnect()
                    except Exception:
                        pass
                await asyncio.sleep(10)

    async def stop_all(self):
        for task in self.active_tasks:
            task.cancel()
            
        if self.active_tasks:
            await asyncio.gather(*self.active_tasks, return_exceptions=True)
            
        self.active_tasks.clear()

async def listen_for_config_reloads(manager: OPCUAManager, redis_client: aioredis.Redis):
    """Lauscht auf Events von FastAPI, wenn neue Variablen gespeichert wurden."""
    pubsub = redis_client.pubsub()
    await pubsub.subscribe("opcua_config_reload")
    logger.info("Lausche auf Konfigurations-Updates (Redis Pub/Sub)...")

    async for message in pubsub.listen():
        if message["type"] == "message":
            logger.info("🔄 Neue Variablenauswahl erkannt! Erneuere OPC UA Subscriptions...")
            await manager.stop_all()
            await manager.start_monitoring()

async def main():
    redis_client = aioredis.from_url(REDIS_URL, decode_responses=True)
    manager = OPCUAManager(redis_client)

    await asyncio.gather(
        manager.start_monitoring(),
        listen_for_config_reloads(manager, redis_client)
    )

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Worker manuell beendet.")