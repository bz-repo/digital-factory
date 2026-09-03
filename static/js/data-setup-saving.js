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
  const opcuaUserCertDerBtn = document.getElementById('opcua-user-cert-download-der');
  const opcuaUserCertPemBtn = document.getElementById('opcua-user-cert-download-pem');
  const opcuaUserCertZipBtn = document.getElementById('opcua-user-cert-download-zip');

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

      if (data.reachable === false) {
        messageBox.innerHTML = `⚠️ <strong>Hinweis:</strong> ${data.message} (ID: ${data.id})<br><span style="color: #d9534f;">Zieladresse per TCP nicht erreichbar. Bitte IP/Port und Netzwerkverbindung prüfen.</span>`;
      } else {
        messageBox.textContent = `${data.message} (ID: ${data.id})`;
      }

      urlInput.value = '';
      nameInput.value = '';
      mqttTopicInput.value = '';
      mqttUsernameInput.value = '';
      mqttPasswordInput.value = '';

      if (opcuaUsernameInput) opcuaUsernameInput.value = '';
      if (opcuaPasswordInput) opcuaPasswordInput.value = '';

      mqttFields.style.display = 'none';
      if (opcuaFields) opcuaFields.style.display = 'none';

      if (data.protocol === 'OPCUA') {
        currentConnectionId = data.id;
        currentConnectionName = data.name;

        window.dispatchEvent(new CustomEvent('opcuaSetupCreated', {
          detail: {
            connectionId: data.id,
            name: data.name,
            reachable: data.reachable
          }
        }));

        document.getElementById('broker-form').style.display = 'none';
        document.getElementById('opcua-security-config').style.display = 'block';

        const reachabilityWarning = document.getElementById('opcua-reachability-warning');
        if (reachabilityWarning) {
          reachabilityWarning.style.display = data.reachable ? 'none' : 'block';
        }

        const actionDiv = document.getElementById('opcua-endpoints-action');
        if (actionDiv) actionDiv.style.display = 'block';

        const discoverBtn = document.getElementById('discover-endpoints-btn');
        if (discoverBtn) {
          discoverBtn.disabled = false;
          discoverBtn.onclick = async () => {
            discoverBtn.disabled = true;
            await loadOpcUaEndpoints(data.id, data.reachable);
          };
        }
      }
        else {
        window.dispatchEvent(new CustomEvent('brokerSaved', {
          detail: {
            connectionId: data.id,
            name: data.name,
            protocol: data.protocol
          }
        }));
      }
    } catch (error) {
      console.error('Fehler beim Speichern der Verbindung:', error);
      messageBox.textContent = `Fehler beim Speichern: ${error.message}`;
    } finally {
      sendBtn.disabled = false;
      sendBtn.textContent = 'Konfiguration speichern';
    }
  });

  let currentOpcUaEndpoints = [];
  let currentConnectionId = null;
  let currentConnectionName = null;

  async function loadOpcUaEndpoints(connectionId, isReachable = true) {
    currentConnectionId = connectionId;
    const loading = document.getElementById('opcua-endpoints-loading');
    const errorDiv = document.getElementById('opcua-endpoints-error');
    const content = document.getElementById('opcua-endpoints-content');
    const select = document.getElementById('opcua-endpoint-select');
    const countP = document.getElementById('opcua-endpoints-count');
    const actionDiv = document.getElementById('opcua-endpoints-action');
    const reachabilityWarning = document.getElementById('opcua-reachability-warning');

    if (reachabilityWarning) {
      reachabilityWarning.style.display = isReachable ? 'none' : 'block';
    }
    if (actionDiv) {
      actionDiv.style.display = 'none';
    }

    loading.style.display = 'block';
    errorDiv.style.display = 'none';
    content.style.display = 'none';
    select.innerHTML = '';

    try {
      const res = await fetch(`/api/opcua-endpoints/${connectionId}`);
      const data = await res.json();

      if (!res.ok) throw new Error(data.detail || 'Fehler beim Laden der Endpoints');

      currentOpcUaEndpoints = data.endpoints;
      countP.textContent = `${currentOpcUaEndpoints.length} OPC-UA Sicherheitsendpoints gefunden.`;

      currentOpcUaEndpoints.forEach((ep, index) => {
        const option = document.createElement('option');
        option.value = index;
        let icon = "🔒 Verschlüsselt";
        if (ep.security_mode === "Sign") icon = "✍ Signiert";
        if (ep.security_mode === "None") icon = "⚠ Unverschlüsselt";

        option.textContent = `${ep.security_policy} / ${ep.security_mode} (${icon})`;
        select.appendChild(option);
      });

      select.addEventListener('change', () => {
        updateOpcUaAuthModes(currentOpcUaEndpoints[select.value]);
      });

      if (currentOpcUaEndpoints.length > 0) {
        updateOpcUaAuthModes(currentOpcUaEndpoints[0]);
      }

      loading.style.display = 'none';
      content.style.display = 'block';
    } catch (err) {
      console.error(err);
      loading.style.display = 'none';
      errorDiv.style.display = 'block';
      errorDiv.textContent = 'OPC-UA Endpoints konnten nicht ermittelt werden: ' + err.message;
    }
  }

  function updateOpcUaAuthModes(endpoint) {
    if (!opcuaAuthMode) return;

    Array.from(opcuaAuthMode.options).forEach(opt => {
      if (endpoint.auth_modes.includes(opt.value)) {
        opt.style.display = '';
        opt.disabled = false;
      } else {
        opt.style.display = 'none';
        opt.disabled = true;
      }
    });

    if (!endpoint.auth_modes.includes(opcuaAuthMode.value)) {
      opcuaAuthMode.value = endpoint.auth_modes[0] || 'anonymous';
    }

    opcuaAuthMode.dispatchEvent(new Event('change'));
  }

  document.getElementById('save-opcua-security-btn')?.addEventListener('click', async () => {
    const btn = document.getElementById('save-opcua-security-btn');
    const select = document.getElementById('opcua-endpoint-select');
    const ep = currentOpcUaEndpoints[select.value];

    if (!ep) return;

    const authMode = opcuaAuthMode.value;
    const payload = {
      connection_id: currentConnectionId,
      endpoint_url: ep.endpoint_url,
      security_policy: ep.security_policy,
      security_policy_uri: ep.security_policy_uri,
      security_mode: ep.security_mode,
      auth_mode: authMode,
      auth_username: authMode === 'user_password'
        ? (opcuaUsernameInput.value.trim() || null)
        : null,
      auth_password: authMode === 'user_password'
        ? (opcuaPasswordInput.value || null)
        : null
    };

    if (authMode === 'user_password') {
      payload.auth_username = opcuaUsernameInput.value.trim();
      payload.auth_password = opcuaPasswordInput.value;
    }

    btn.disabled = true;
    btn.textContent = 'Speichern...';

    try {
      const res = await fetch('/api/opcua-security-selection', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail);

      if (authMode === 'certificate' && opcuaUserCertDownloadArea) {
        if (opcuaUserCertDerBtn) opcuaUserCertDerBtn.href = `/api/opcua/user-certificate/${currentConnectionId}/download?format=der`;
        if (opcuaUserCertPemBtn) opcuaUserCertPemBtn.href = `/api/opcua/user-certificate/${currentConnectionId}/download?format=pem`;
        if (opcuaUserCertZipBtn) opcuaUserCertZipBtn.href = `/api/opcua/user-certificate/${currentConnectionId}/download?format=zip`;

        opcuaUserCertDownloadArea.style.display = 'block';
      }

      btn.textContent = 'Erfolgreich gespeichert!';
      btn.classList.replace('btn-primary', 'btn-success');

      window.dispatchEvent(new CustomEvent('brokerSaved', {
        detail: {
          connectionId: currentConnectionId,
          name: currentConnectionName,
          protocol: 'OPCUA'
        }
      }));
      window.dispatchEvent(new CustomEvent('opcuaSecuritySaved'));
    } catch (err) {
      console.error(err);
      alert('Fehler: ' + err.message);
      btn.disabled = false;
      btn.textContent = 'Security-Auswahl speichern';
    }
  });
});