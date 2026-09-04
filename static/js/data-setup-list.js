document.addEventListener('DOMContentLoaded', () => {
    loadActiveMachines();

    window.addEventListener('activeMachinesUpdated', loadActiveMachines);
});

async function loadActiveMachines() {
    const container = document.getElementById('active-machines-container');
    if (!container) return;

    try {
        const response = await fetch('/api/active-connections');
        const result = await response.json();

        if (result.status === 'success' && Array.isArray(result.data) && result.data.length > 0) {
            renderActiveMachines(result.data);
        } else {
            container.innerHTML = '<p class="text-muted small">Aktuell werden keine Maschinen überwacht.</p>';
        }
    } catch (error) {
        console.error('Fehler beim Laden der überwachten Maschinen:', error);
        container.innerHTML = '<p class="text-danger small">Fehler beim Laden der Maschinenliste.</p>';
    }
}

function renderActiveMachines(connections) {
    const container = document.getElementById('active-machines-container');
    container.innerHTML = '';

    const listGroup = document.createElement('ul');
    listGroup.className = 'active-machines-list';

    connections.forEach(conn => {
        const li = document.createElement('li');
        li.className = 'active-machine-item';

        const nameSpan = document.createElement('span');
        nameSpan.className = 'machine-name';
        nameSpan.textContent = conn.name || 'Unbenannte Maschine';

        const deleteBtn = document.createElement('button');
        deleteBtn.type = 'button';
        deleteBtn.className = 'btn-delete-machine';
        deleteBtn.title = `Maschine "${conn.name}" löschen`;
        deleteBtn.setAttribute('aria-label', `Maschine ${conn.name} löschen`);
        deleteBtn.innerHTML = '&#10005;';

        deleteBtn.addEventListener('click', () => {
            deleteMachine(conn.connection_id, conn.name);
        });

        li.appendChild(nameSpan);
        li.appendChild(deleteBtn);
        listGroup.appendChild(li);
    });

    container.appendChild(listGroup);
}

async function deleteMachine(connectionId, machineName) {
    const confirmed = confirm(
        `Möchten Sie die Maschine "${machineName}" wirklich löschen?`
    );
    
    if (!confirmed) return;

    try {
        const response = await fetch(`/api/opcua-connections/${connectionId}`, {
            method: 'DELETE'
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.detail || 'Fehler beim Löschen der Maschine.');
        }

        loadActiveMachines();
    } catch (error) {
        console.error('Fehler beim Löschen der Maschine:', error);
        alert(`Löschen fehlgeschlagen: ${error.message}`);
    }
}