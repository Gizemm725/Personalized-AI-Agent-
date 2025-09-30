document.addEventListener('DOMContentLoaded', () => {
  const form = document.getElementById('chatForm');
  const input = document.getElementById('messageInput');
  const messages = document.getElementById('messages');

  // Stabil bir oturum için tarayıcıya özel session_id
  let sessionId = localStorage.getItem('chat_session_id');
  if (!sessionId) {
    sessionId = `sess_${Date.now()}_${Math.random().toString(36).slice(2, 8)}`;
    localStorage.setItem('chat_session_id', sessionId);
  }

  function addMessage(text, isBot = false) {
    const div = document.createElement('div');
    div.className = `message ${isBot ? 'bot-message' : 'user-message'}`;
    div.textContent = text;
    messages.appendChild(div);
    messages.scrollTop = messages.scrollHeight;
  }

  form.addEventListener('submit', async (e) => {
    e.preventDefault();
    const msg = input.value.trim();
    if (!msg) return;

    addMessage(msg, false);
    input.value = '';

    try {
      const res = await fetch('chat_api/', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          message: msg,
          session_id: sessionId,
          chunking: true,
          chunk_size: 300,
          overlap: 100
        })
      });

      if (!res.ok) {
        addMessage('Sunucu hatası oluştu.', true);
        return;
      }

      const data = await res.json();
      const reply = data.reply || 'Cevap alınamadı.';
      addMessage(reply, true);
    } catch (err) {
      console.error('İstek hatası:', err);
      addMessage('Ağ hatası oluştu.', true);
    }
  });
});
