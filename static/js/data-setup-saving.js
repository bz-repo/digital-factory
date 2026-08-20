document.addEventListener('DOMContentLoaded', () => {
  const urlInput = document.getElementById('broker-url');
  const nameInput = document.getElementById('broker-name');
  const sendBtn = document.getElementById('send-btn');
  const messageBox = document.getElementById('message-box');
  
  const mqttFields = document.getElementById('mqtt-extra-fields');
  const mqttTopicInput = document.getElementById('mqtt-topic');
  const mqttUsernameInput = document.getElementById('mqtt-username');
  const mqttPasswordInput = document.getElementById('mqtt-password');

  const opcuaFields = document.getElementById('opcua-extra-fields');
  const opcuaSecurityPolicy = document.getElementById('opcua-security-policy');
  const opcuaAuthMode = document.getElementById('opcua-auth-mode');
  const opcuaUserFields = document.getElementById('opcua-user-auth-fields');
  const opcuaCertFields = document.getElementById('opcua-cert-auth-fields');
  const opcuaUsernameInput = document.getElementById('opcua-username');
  const opcuaPasswordInput = document.getElementById('opcua-password');
  const opcuaUserCertDownloadArea = document.getElementById('opcua-user-cert-download-area');
  const opcuaUserCertDownloadBtn = document.getElementById('opcua-user-cert-download-btn');

  if (opcuaAuthMode) {
    opcuaAuthMode.addEventListener('change', () => {
      const mode = opcuaAuthMode.value;
      if (mode === 'user_password') {
        opcuaUserFields.style.display = 'block';
        opcuaCertFields.style.display = 'none';
      } else if (mode === 'certificate') {
        opcuaUserFields.style.display = 'none';
        opcuaCertFields.style.display = 'block';
      } else {
        opcuaUserFields.style.display = 'none';
        opcuaCertFields.style.display = 'none';
      }
    });
  }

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
      if (opcuaFields) opcuaFields.style.display = 'none';
    } else if (protocol === 'OPCUA') {
      mqttFields.style.display = 'none';
      if (opcuaFields) opcuaFields.style.display = 'block';
    } else {
      mqttFields.style.display = 'none';
      if (opcuaFields) opcuaFields.style.display = 'none';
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
    } else if (protocol === 'OPCUA') {
      const authMode = opcuaAuthMode ? opcuaAuthMode.value : 'anonymous';
      payload.auth_mode = authMode;
      payload.security_policy = opcuaSecurityPolicy ? opcuaSecurityPolicy.value : 'Basic256Sha256';

      if (authMode === 'user_password') {
        payload.auth_username = opcuaUsernameInput.value.trim() || null;
        payload.auth_password = opcuaPasswordInput.value || null;
      } else if (authMode === 'certificate') {
        payload.auth_mode = 'certificate';
      }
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

      if (opcuaUsernameInput) opcuaUsernameInput.value = '';
      if (opcuaPasswordInput) opcuaPasswordInput.value = '';
      
      if (data.protocol === 'OPCUA' && data.auth_mode === 'certificate' && data.user_certificate_available === true) {
          if (opcuaUserCertDownloadArea && opcuaUserCertDownloadBtn) {
              opcuaUserCertDownloadBtn.href = `/api/opcua/user-certificate/${data.id}/download`;
              opcuaUserCertDownloadArea.style.display = 'block';
          }
      } else {
          if (opcuaAuthMode) opcuaAuthMode.value = 'anonymous';
          if (opcuaUserFields) opcuaUserFields.style.display = 'none';
          if (opcuaCertFields) opcuaCertFields.style.display = 'none';
          if (opcuaUserCertDownloadArea) opcuaUserCertDownloadArea.style.display = 'none';
      }

      window.dispatchEvent(new CustomEvent('brokerSaved', { 
        detail: { 
          connectionId: data.id, 
          name: data.name, 
          protocol: data.protocol 
        } 
      }));

      mqttFields.style.display = 'none';
      if (opcuaFields) opcuaFields.style.display = 'none';

    } catch (error) {
      console.error('Fehler beim Speichern der Verbindung:', error);
      messageBox.textContent = `Fehler beim Speichern: ${error.message}`;
    } finally {
      sendBtn.disabled = false;
      sendBtn.textContent = 'Konfiguration speichern';
    }
  });
});