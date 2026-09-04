document.addEventListener('DOMContentLoaded', () => {
  const opcContainer = document.getElementById('opcua-selection-container');
  const opcInfo = document.getElementById('opcua-connection-info');
  const loadNodesBtn = document.getElementById('load-opcua-nodes-btn');
  const loadingIndicator = document.getElementById('opcua-nodes-loading');
  const nodesTree = document.getElementById('opcua-nodes-tree');
  const saveSelectionBtn = document.getElementById('save-opcua-selection-btn');
  const selectionMsg = document.getElementById('opcua-selection-message');

  const cancelBtn = document.getElementById('cancel-opcua-setup-btn');

  let activeConnectionId = null;
  
  loadNodesBtn.disabled = true;
  
  window.addEventListener('opcuaSecuritySaved', () => {
    loadNodesBtn.disabled = false;
  });

  if (cancelBtn) {
    cancelBtn.addEventListener('click', async () => {
        if (!activeConnectionId) {
          resetSetupForm();
          return;
        }

        if (confirm('Möchten Sie die Einrichtung dieser SPS wirklich abbrechen?')) {
            try {
                await fetch(`/api/broker-data/${activeConnectionId}`, {
                    method: 'DELETE'
                });
            } catch (err) {
                console.warn('Fehler beim Löschen des Entwurfs:', err);
            } finally {
                resetSetupForm();
            }
        }
    });
  }

  function resetSetupForm() {
    activeConnectionId = null;
    opcContainer.style.display = 'none';
    loadNodesBtn.disabled = true;

    const securityConfig = document.getElementById('opcua-security-config');
    const brokerForm = document.getElementById('broker-form');

    if (securityConfig) {
      securityConfig.style.display = 'none';
    }

    if (brokerForm) {
      brokerForm.style.display = 'block';
    }

    nodesTree.innerHTML = '';
    selectionMsg.textContent = '';
    
    const urlInput = document.getElementById('broker-url');
    const nameInput = document.getElementById('broker-name');
    const msgBox = document.getElementById('message-box');
    
    if (urlInput) urlInput.value = '';
    if (nameInput) nameInput.value = '';
    if (msgBox) msgBox.textContent = '';
  }

  window.addEventListener('opcuaSetupCreated', (e) => {
    const { connectionId, name } = e.detail;

    activeConnectionId = connectionId;
    opcInfo.textContent = `${name} (ID: ${connectionId})`;
  });

  window.addEventListener('brokerSaved', (e) => {
    const { connectionId, name, protocol } = e.detail;

    if (protocol === 'OPCUA') {
      activeConnectionId = connectionId;
      opcInfo.textContent = `${name} (ID: ${connectionId})`;
      opcContainer.style.display = 'block';
      nodesTree.innerHTML = '<em style="color: #6c757d;">Klicken Sie auf "Variablen laden", um die Knotenstruktur abzurufen.</em>';
      saveSelectionBtn.disabled = true;
      selectionMsg.textContent = '';
      
      opcContainer.scrollIntoView({ behavior: 'smooth' });
    } else {
      opcContainer.style.display = 'none';
      activeConnectionId = null;
    }
  });

  loadNodesBtn.addEventListener('click', async () => {
    if (!activeConnectionId) {
      alert('Keine aktive OPC UA Verbindung ausgewählt.');
      return;
    }

    loadingIndicator.style.display = 'block';
    loadNodesBtn.disabled = true;
    nodesTree.innerHTML = '';
    selectionMsg.textContent = '';

    try {
      const response = await fetch(`/api/opcua-nodes/${activeConnectionId}`);
      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || `Server-Fehler: ${response.status}`);
      }

      if (!data.nodes || data.nodes.length === 0) {
        nodesTree.innerHTML = '<em>Keine Variablen/Knoten auf dem OPC UA Server gefunden.</em>';
        saveSelectionBtn.disabled = true;
      } else {
        renderNodesTree(data.nodes, nodesTree);
        saveSelectionBtn.disabled = false;
      }

    } catch (err) {
      console.error('Fehler beim Laden der OPC UA Knoten:', err);
      nodesTree.innerHTML = `<span style="color: red;">Fehler beim Laden: ${err.message}</span>`;
      saveSelectionBtn.disabled = true;
    } finally {
      loadingIndicator.style.display = 'none';
      loadNodesBtn.disabled = false;
    }
  });

  function renderNodesTree(nodes, parentElement) {
    const ul = document.createElement('ul');
    ul.style.listStyleType = 'none';
    ul.style.paddingLeft = '15px';

    nodes.forEach(node => {
      const li = document.createElement('li');
      li.style.margin = '4px 0';

      if (node.type === 'variable') {
        li.innerHTML = `
          <label style="cursor: pointer;">
            <input type="checkbox" class="opc-variable-checkbox" value="${node.node_id}" data-name="${node.name}">
            📄 <strong>${node.name}</strong> <small style="color: #6c757d;">(${node.node_id})</small>
          </label>
        `;
      } else if (node.type === 'folder') {
        li.innerHTML = `📁 <strong>${node.name}</strong>`;
        if (node.children && node.children.length > 0) {
          renderNodesTree(node.children, li);
        }
      }
      ul.appendChild(li);
    });

    parentElement.appendChild(ul);
  }

  saveSelectionBtn.addEventListener('click', async () => {
    if (!activeConnectionId) return;

    const checkedBoxes = document.querySelectorAll('.opc-variable-checkbox:checked');
    if (checkedBoxes.length === 0) {
      alert('Bitte wählen Sie mindestens eine Variable aus.');
      return;
    }

    const selectedVariables = Array.from(checkedBoxes).map(cb => ({
      node_id: cb.value,
      node_name: cb.getAttribute('data-name')
    }));

    saveSelectionBtn.disabled = true;
    saveSelectionBtn.textContent = 'Speichere Auswahl...';
    selectionMsg.textContent = '';

    try {
      const response = await fetch('/api/opcua-selection', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          connection_id: activeConnectionId,
          selected_nodes: selectedVariables
        })
      });

      const result = await response.json();

      if (!response.ok) {
        throw new Error(result.detail || `Server-Fehler: ${response.status}`);
      }

      selectionMsg.style.color = 'green';
      selectionMsg.textContent = `✅ ${result.message} (${result.saved_count} Variablen gespeichert).`;

      window.dispatchEvent(new CustomEvent('activeMachinesUpdated'));

    } catch (err) {
      console.error('Fehler beim Speichern der Variablenauswahl:', err);
      selectionMsg.style.color = 'red';
      selectionMsg.textContent = `Fehler: ${err.message}`;
    } finally {
      saveSelectionBtn.disabled = false;
      saveSelectionBtn.textContent = 'Ausgewählte Variablen speichern';
    }
  });
});