# To-do list for code implementation and refactoring
Next steps...

### Data processing from SPS via broker adress:
For OPC UA:
- Until now: Only live data values are shown in frontend -> No analysis yet! (And only from OPC UA)

For MQTT:
- Will be implemented later

### After that
- Integrate remaining browser alerts into page

### Later
- Prove implementation of Alembic for automatic db update
- example below

### Proving of ressources
- Gunicorn and Uvicorn workers right in docker-compose.yml?

## Final
### Prove docker-compose.yml
- Add registry builds
- Prove Nginx port
- Prove static mounts

### Files
- Check .env variables and environment variables in docker-compose.yml

### Add desctription
- In README.md or extra file
- Description of individual files an how they work together
- Overall description how the services work
- Description of how to set up all

### Important
API endpoint security check and open port control (even if it runs isolated / on-premises)!

## Future implementation
- View README
- Compare with quality management and measurement technology -> Which functions are missing? -> For example: SPC

## For Alembic implementation

**Alembic: Zukünftige Schema-Migrationen ohne Datenverlust**

`Base.metadata.create_all` hat eine entscheidende Einschränkung: Es erstellt ausschließlich Tabellen, die noch **gar nicht** in der Datenbank existieren. Sobald eine Tabelle wie `broker_connections` bereits existiert und du im Python-Code neue Spalten hinzufügst, ignoriert `create_all` diese Änderungen komplett. Ohne Alembic müsstest du entweder die Datenbank manuell per SQL patchen (`ALTER TABLE ...`) oder jedes Mal das Volume löschen.

**Vorteile von Alembic**

* **Kein Datenverlust:** Bestehende Produktionsdaten bleiben bei Schema-Änderungen (neue Tabellen, neue Spalten, geänderte Typen) erhalten.
* **Keine Volume-Resets:** Du musst die Datenbank nie wieder zurücksetzen oder neu aufsetzen.
* **Versionierung:** Jede Änderung am Datenbankschema wird als reversible Migrationsdatei versioniert (inklusive Rollback-Möglichkeit).

**Einrichtung & Workflow für dein asynchrones Setup**

1. **Alembic initialisieren (im Backend-Verzeichnis):**
```bash
alembic init -t async alembic

```


2. **`alembic/env.py` konfigurieren:**
Metadaten aus deinem `db_service.py` und die Engine/URL verknüpfen:


```python
from db_service import Base
from config import DATABASE_URL

target_metadata = Base.metadata
config.set_main_option("sqlalchemy.url", DATABASE_URL)

```


3. **Migration automatisch generieren lassen:**
Alembic vergleicht den Zustand der echten Datenbank mit deinen SQLAlchemy-Modellen und erzeugt das Migrationsskript:
```bash
alembic revision --autogenerate -m "add_opcua_auth_fields"

```


4. **`docker-compose.yml` anpassen:**
Ersetze den `db-init`-Befehl durch den Alembic-Upgrade-Befehl:


```yaml
# Vorher:
# command: python -c "import asyncio, db_service; asyncio.run(db_service.init_db())"
# Neu:
command: alembic upgrade head

```



Damit migriert sich die Datenbank bei jedem Deployment vollautomatisch auf den neuesten Stand, ohne dass ein Service neu initialisiert oder Daten gelöscht werden müssen.