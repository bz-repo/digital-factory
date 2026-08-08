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

# Processing of broker adress from app.py:

