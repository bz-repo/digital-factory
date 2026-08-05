# Digital Factory
Building an open source tool for ERP and digital data processing.

## ROI
- Manage all files and documents in one application and ask a chatbot for informations
- Predictive maintenance to get alerts about unusual sensor data

## Functions
1. Own file database combined with llm research
2. MQTT / OPC UA interface for machine data processing
3. Web UI for summaries and file upload

### For predictive maintenance:
- SPS data (from Codesys in this example) is send via OPC UA or MQTT
- backend processing with specific models

Implementation:
- for standard processing with live data unsupervised learning is used like autoencoder
- in the future there will be a function to use ml models like XGBoost, LightGBM or Random Forest for supervised learning with historical data

## Deployment
One file deployment via Docker on your private hardware or on a VPS.