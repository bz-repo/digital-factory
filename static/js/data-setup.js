// Broker Adresse ans Backend

document.getElementById('send-btn').addEventListener('click', () => {
  const urlValue = document.getElementById('broker-url').value;

  if (!urlValue) {
    alert('Bitte geben Sie eine Adresse ein!');
    return;
  }

  fetch('/api/post/broker-url', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ broker_url: urlValue })
  })
  .then(response => {
    if (!response.ok) {
      throw new Error(`Server-Fehler: ${response.status}`);
    }
    return response.json();
  })
  .then(data => {
    alert('Adresse erfolgreich gesendet!');
  })
  .catch(error => {
    console.error('Fehler:', error);
    alert('Senden fehlgeschlagen.');
  });
});