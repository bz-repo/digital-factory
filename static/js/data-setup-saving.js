document.addEventListener('DOMContentLoaded', () => {
  const urlInput = document.getElementById('broker-url');
  const nameInput = document.getElementById('broker-name');
  const sendBtn = document.getElementById('send-btn');
  const messageBox = document.getElementById('message-box');
  
  const mqttFields = document.getElementById('mqtt-extra-fields');
  const mqttTopicInput = document.getElementById('mqtt-topic');
  const mqttUsernameInput = document.getElementById('mqtt-username');
  const mqttPasswordInput = document.getElementById('mqtt-password');

  function detectProtocol(url) {
    const cleanUrl = url.trim().toLowerCase();
    if (cleanUrl.startsWith('mqtt://') || cleanUrl.startsWith('mqtts://') || cleanUrl.startsWith('ws://') || cleanUrl.startsWith('wss://')) {
      return 'MQTT';
    }
    if (cleanUrl.startsWith('opc.tcp://')) {
      return 'OPCUA';
    }
    return 'UNKNOWN';
  }

  urlInput.addEventListener('input', () => {
    const protocol = detectProtocol(urlInput.value);
    
    if (protocol === 'MQTT') {
      mqttFields.style.display = 'block';
    } else {
      mqttFields.style.display = 'none';
    }
  });

  const form = document.getElementById('broker-form');

  form.addEventListener('submit', async (e) => {
    e.preventDefault();
    const urlValue = urlInput.value.trim();
    const nameValue = nameInput.value.trim();
    const protocol = detectProtocol(urlValue);

    messageBox.textContent = '';

    if (!urlValue || !nameValue) {
      alert('Bitte geben Sie sowohl einen Namen als auch eine Broker-Adresse ein!');
      return;
    }

    const payload = {
      broker_url: urlValue,
      broker_name: nameValue,
      protocol: protocol
    };

    if (protocol === 'MQTT') {
      const topicValue = mqttTopicInput.value.trim();
      if (!topicValue) {
        alert('Für eine MQTT-Verbindung muss mindestens ein Topic angegeben werden!');
        return;
      }

      payload.mqtt_topic = topicValue;
      payload.mqtt_username = mqttUsernameInput.value.trim() || null;
      payload.mqtt_password = mqttPasswordInput.value || null;
    }

    sendBtn.disabled = true;
    sendBtn.textContent = 'Speichern...';

    try {
      const response = await fetch('/api/broker-data', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || `Server-Fehler: ${response.status}`);
      }

      messageBox.textContent = `${data.message} (ID: ${data.id})`;

      urlInput.value = '';
      nameInput.value = '';
      mqttTopicInput.value = '';
      mqttUsernameInput.value = '';
      mqttPasswordInput.value = '';

      window.dispatchEvent(new CustomEvent('brokerSaved', { 
        detail: { 
          connectionId: data.id, 
          name: data.name, 
          protocol: data.protocol 
        } 
      }));

      mqttFields.style.display = 'none';

    } catch (error) {
      console.error('Fehler beim Speichern der Verbindung:', error);
      messageBox.textContent = `Fehler beim Speichern: ${error.message}`;
    } finally {
      sendBtn.disabled = false;
      sendBtn.textContent = 'Konfiguration speichern';
    }
  });
});