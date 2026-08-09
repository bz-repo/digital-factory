from asyncua import ua
from config import get_logger

logger = get_logger(__name__)

"""
Für die Broker Adressen und Sensordaten Verarbeitung:

1. API-KONFIGURATION: Dynamisches Abrufen der Broker-IPs, Topics & Node-IDs
-> Bibliotheken: requests (synchron) oder httpx (asynchron)
2. PROTOKOLL-VERBINDUNG: Auslesen der Live-Sensordaten vom Broker/Server
-> MQTT: paho-mqtt
-> OPC UA: asyncua
3. DATENBEREINIGUNG & SCHEMAPRÜFUNG: Ungültige Werte, Ausreißer & JSON-Fehler filtern
-> Schema-Validierung: pydantic
-> Rausch- & Signalfilterung: numpy oder pandas
4. SPEICHERUNG: Nur relevante/gefilterte Kernwerte in die Datenbank schreiben
-> Time-Series (z. B. InfluxDB): influxdb-client
-> SQL / TimescaleDB: psycopg2-binary oder sqlalchemy
5. ASYNCHRONE ABLAUFSTEUERUNG: Hauptschleife für dauerhaften Datenempfang
-> Bibliotheken: asyncio (Python-Standard) oder apscheduler (für zeitgesteuerte API-Re-Syncs)
"""

# OPC UA Knoten holen:
async def browse_opcua_nodes_recursive(node, max_depth=3, current_depth=0):
    if current_depth >= max_depth:
        return []

    result = []
    try:
        children = await node.get_children()
        for child in children:
            node_class = await child.read_node_class()
            display_name = await child.read_display_name()
            node_id_str = child.nodeid.to_string()

            if node_class == ua.NodeClass.Variable:
                result.append({
                    "node_id": node_id_str,
                    "name": display_name.Text,
                    "type": "variable"
                })
            elif node_class == ua.NodeClass.Object or node_class == ua.NodeClass.Folder:
                sub_children = await browse_opcua_nodes_recursive(child, max_depth, current_depth + 1)
                if sub_children:
                    result.append({
                        "node_id": node_id_str,
                        "name": display_name.Text,
                        "type": "folder",
                        "children": sub_children
                    })
    except Exception as e:
        logger.warning(f"Fehler beim Browsen von Node {node}: {e}")

    return result