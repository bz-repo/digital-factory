document.addEventListener("DOMContentLoaded", () => {
    initDashboard();
});

let ws = null;

async function initDashboard() {
    const container = document.getElementById("dashboard-container");

    try {
        const response = await fetch("/api/active-connections");
        const result = await response.json();

        if (result.status === "success" && result.data && result.data.length > 0) {
            renderDashboard(result.data);
            connectWebSocket();
        } else {
            renderEmptyState();
        }
    } catch (error) {
        console.error("Fehler beim Laden der Maschinenkonfiguration:", error);
        container.innerHTML = `
            <div class="alert alert-danger" role="alert">
                Fehler beim Laden der Maschinendaten. Bitte versuchen Sie es später erneut.
            </div>`;
    }
}

function renderEmptyState() {
    const container = document.getElementById("dashboard-container");
    const statusBadge = document.getElementById("ws-status");
    if (statusBadge) statusBadge.style.display = "none";

    container.innerHTML = `
        <div class="card text-center p-5 shadow-sm border-0 bg-light">
            <div class="card-body">
                <h4 class="card-title text-secondary">Noch keine Maschinen / SPS hinzugefügt</h4>
                <p class="card-text text-muted">
                    Es wurden bisher keine aktiven OPC UA oder MQTT Verbindungen mit konfigurierten Variablen gefunden.
                </p>
                <a href="/data-setup" class="btn btn-primary mt-2">
                    Jetzt erste SPS hinzufügen
                </a>
            </div>
        </div>
    `;
}

function renderDashboard(connections) {
    const container = document.getElementById("dashboard-container");
    container.innerHTML = "";

    connections.forEach((conn) => {
        const card = document.createElement("div");
        card.className = "card mb-4 shadow-sm border-0";

        let nodesHtml = "";
        conn.nodes.forEach((node) => {
            const displayName = node.node_name || node.node_id;
            nodesHtml += `
                <tr data-connection-id="${conn.connection_id}" data-node-id="${node.node_id}">
                    <td class="fw-bold">${escapeHtml(displayName)}</td>
                    <td class="text-muted small text-break">${escapeHtml(node.node_id)}</td>
                    <td class="node-value text-end fw-bold text-primary">Warte auf Daten...</td>
                    <td class="node-timestamp text-end text-muted small" style="min-width: 150px;">-</td>
                </tr>
            `;
        });

        card.innerHTML = `
            <div class="card-header bg-white border-bottom-0 pt-3 d-flex justify-content-between align-items-center">
                <h5 class="card-title m-0 text-dark">${escapeHtml(conn.name)}</h5>
                <span class="badge bg-light text-dark border">${escapeHtml(conn.broker_url)}</span>
            </div>
            <div class="card-body p-0">
                <div class="table-responsive">
                    <table class="table table-hover align-middle mb-0">
                        <thead class="table-light">
                            <tr>
                                <th>Variable</th>
                                <th>Node ID</th>
                                <th class="text-end">Aktueller Wert</th>
                                <th class="text-end">Zeitstempel</th>
                            </tr>
                        </thead>
                        <tbody>
                            ${nodesHtml}
                        </tbody>
                    </table>
                </div>
            </div>
        `;

        container.appendChild(card);
    });
}

function connectWebSocket() {
    const statusBadge = document.getElementById("ws-status");
    
    // Falls ws_app auf demselben Host/Port per Reverse Proxy läuft (/ws/live-data)
    // Wenn ws_app auf einem separaten Port läuft (z.B. 8001), hier `ws://localhost:8001/ws/live-data` anpassen:
    const protocol = window.location.protocol === "https:" ? "wss:" : "ws:";
    const wsUrl = `${protocol}//${window.location.host}/ws/live-data`;

    ws = new WebSocket(wsUrl);

    ws.onopen = () => {
        if (statusBadge) {
            statusBadge.className = "badge bg-success mb-3";
            statusBadge.textContent = "● Live Verbunden";
        }
    };

    ws.onmessage = (event) => {
        try {
            const payload = JSON.parse(event.data);
            updateNodeValue(payload);
        } catch (e) {
            console.error("Fehler beim Verarbeiten der WebSocket-Nachricht:", e);
        }
    };

    ws.onerror = (err) => {
        console.error("WebSocket Fehler:", err);
    };

    ws.onclose = () => {
        if (statusBadge) {
            statusBadge.className = "badge bg-warning text-dark mb-3";
            statusBadge.textContent = "Verbindung getrennt. Reconnect in 3s...";
        }
        setTimeout(connectWebSocket, 3000);
    };
}

function updateNodeValue(data) {
    const escapedNodeId = CSS.escape(data.node_id);
    const selector = `tr[data-connection-id="${data.connection_id}"][data-node-id="${escapedNodeId}"]`;
    const row = document.querySelector(selector);

    if (!row) return;

    const valueTd = row.querySelector(".node-value");
    const timeTd = row.querySelector(".node-timestamp");

    if (valueTd) {
        valueTd.textContent = data.value !== null ? data.value : "null";
        
        valueTd.classList.add("bg-warning", "bg-opacity-25");
        setTimeout(() => {
            valueTd.classList.remove("bg-warning", "bg-opacity-25");
        }, 400);
    }

    if (timeTd && data.timestamp) {
        const date = new Date(data.timestamp);
        timeTd.textContent = date.toLocaleTimeString() + "." + date.getMilliseconds().toString().padStart(3, '0');
    }
}

function escapeHtml(str) {
    if (!str) return "";
    return String(str)
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#039;");
}