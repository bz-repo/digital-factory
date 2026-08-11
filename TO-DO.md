# To-do list for code implementation and refactoring
Next steps...

### Data processing from SPS via broker adress:
For OPC UA:
- Implement frontend live data processing in index.html with sensor_data_index.js
- Check the container seperation for the different scripts in backend dictionary and docker-compose.yml (incl. port control)

For MQTT:
- Will be implemented later

### After that
- Adding css and integrate the remaining browser alerts into page
- password encryption db_service.py

### Proving of ressources and async setup
- Async or normal processing?
- Redis and Celery correct implemented?
- Uvicorn worker set in docker-compose.yml?

## Final
### Prove docker-compose.yml
- Add nginx / traefik in docker-compose.yml
- Add depens on status e.g. healthy / started
- Add ressources for the services
- Prove depens on services e.g. depends on db / redis
- Check that all python services interact right with each other and start in the right sequence

### Files
- Add Dockerfiles for python backend
- Check .env variables end environment variables in docker-compose.yml
- Check js files for the right API endpoints (due to different ports / containers)

### Add desctription
- In README.md or extra file
- Description of individual files an how they work together
- Overall description how the services work 

### Important
API endpoint security check and open port control (even if it runs isolated / on-premises)!