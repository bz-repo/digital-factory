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
- Prove implementation of Alembic for db initialization

### Proving of ressources
- Uvicorn workers set in docker-compose.yml?
- Reccources right in docker-compose.yml (also Gunicorn workers)?

## Final
### Prove docker-compose.yml
- Add ressources for the services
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