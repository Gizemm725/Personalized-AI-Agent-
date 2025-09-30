const messagesEl = document.getElementById("messages");
const form = document.getElementById("chatForm");
const input = document.getElementById("messageInput");

// Sayfa yüklendiğinde input'a odaklan
window.addEventListener('DOMContentLoaded', () => {
    input.focus();
});

form.addEventListener("submit", async (e) => {
  e.preventDefault();

  const userMsg = input.value.trim();
  if (!userMsg) return;

  // Kullanıcı mesajını ekle
  addMessage(userMsg, "user");
  input.value = "";

  // Bot cevabı için "yükleniyor" göstergesi
  const loadingEl = addMessage("Yazıyor...", "bot");

  try {
    // Django backend'e isteği gönder
    const res = await fetch("/chat_api/", {
      method: "POST",
      headers: { 
        "Content-Type": "application/json",
        "X-CSRFToken": getCsrfToken() // CSRF token ekle
      },
      body: JSON.stringify({ message: userMsg })
    });
    
    const data = await res.json();

    // "Yazıyor..." mesajını sil ve gerçek cevabı göster
    messagesEl.removeChild(loadingEl);
    
    if (res.ok) {
      addMessage(data.reply || "Cevap alınamadı.", "bot");
    } else {
      addMessage("Hata: " + (data.error || "Bilinmeyen hata"), "bot");
    }
  } catch (err) {
    messagesEl.removeChild(loadingEl);
    addMessage("Bağlantı hatası oluştu!", "bot");
    console.error(err);
  }
});

function addMessage(text, sender) {
  const msgEl = document.createElement("div");
  msgEl.classList.add("message", `${sender}-message`);
  msgEl.innerText = text;
  messagesEl.appendChild(msgEl);
  messagesEl.scrollTop = messagesEl.scrollHeight; // Auto-scroll
  return msgEl;
}

// CSRF token almak için yardımcı fonksiyon
function getCsrfToken() {
  const name = 'csrftoken';
  let cookieValue = null;
  if (document.cookie && document.cookie !== '') {
    const cookies = document.cookie.split(';');
    for (let i = 0; i < cookies.length; i++) {
      const cookie = cookies[i].trim();
      if (cookie.substring(0, name.length + 1) === (name + '=')) {
        cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
        break;
      }
    }
  }
  return cookieValue;
}

// Enter tuşu ile gönderim
input.addEventListener("keypress", (e) => {
  if (e.key === "Enter" && !e.shiftKey) {
    e.preventDefault();
    form.dispatchEvent(new Event("submit"));
  }
});