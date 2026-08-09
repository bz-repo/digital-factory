# To-do list for code implementation and refactoring
Next steps ...

### Data processing from SPS via broker adress:
For OPC UA:
- Extra script for live data handling (sensor_data.py)
- "Select Knotes" implemented -> The knotes are being stored in PostgreSQL
- Now only the live data handling needs to be implemented -> Therefore the saved knotes should be used
- Important: The live data handling / the extra script needs to be processed in an extra Docker container

For MQTT:
- Will be implemented later

### After that
- Building the frontend UI with live data monitoring -> in index.html with sensor_data_index.js
- Adding css and integrate the remaining browser alerts into page

### Proving of ressources and async setup
- Async or normal processing?
- Redis and Celery correct implemented?
- Uvicorn worker set in docker-compose.yml?

## Final
Very important: Api endpoint security check and open port control!