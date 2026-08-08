document.getElementById('send-btn').addEventListener('click', async () => {
  const btn = document.getElementById('send-btn');
  const urlInput = document.getElementById('broker-url');
  const nameInput = document.getElementById('broker-name');

  const urlValue = urlInput.value.trim();
  const nameValue = nameInput.value.trim();

  if (!urlValue || !nameValue) {
    alert('Bitte geben Sie sowohl einen Namen als auch eine Broker-Adresse ein!');
    return;
  }

  btn.disabled = true;
  btn.textContent = 'Speichern...';

  try {
    const response = await fetch('/api/post/broker-data', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        broker_url: urlValue,
        broker_name: nameValue
      })
    });

    const data = await response.json();

    if (!response.ok) {
      throw new Error(data.detail || `Server-Fehler: ${response.status}`);
    }

    alert(`Verbindung "${data.name}" (ID: ${data.id}) erfolgreich gespeichert!`);

    urlInput.value = '';
    nameInput.value = '';

  } catch (error) {
    console.error('Fehler beim Speichern der Verbindung:', error);
    alert(`Fehler beim Speichern: ${error.message}`);
  } finally {
    btn.disabled = false;
    btn.textContent = 'Konfiguration speichern';
  }
});