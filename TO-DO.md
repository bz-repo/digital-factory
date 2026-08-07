# To-do list for code implementation and refactoring
Next steps ...

### Broker adress/name post request and processing
- Js for broker adress is set but need to add broker name to data-setup.js and the api endpoint to app.py
- After that the postgresql setup in config.py should be called in app.py
- Then the name and adress data should be stored in postgresql

### Proving of ressources and async setup
- Async or normal def in app.py for the endpoints?
- When Redis and Celery?
- Is it good to only use uvicorn in docker-compose.yml?

### After that
- backend implementation for reading live sensor data out of the broker adress
- frontend integration with js for live data changes