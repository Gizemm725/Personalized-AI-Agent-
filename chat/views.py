# chat/views.py
from django.shortcuts import render, redirect
from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse
from django.conf import settings
from .models import Message
from django.contrib.auth import login, logout
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.contrib.auth.decorators import login_required
import json
import requests
import numpy as np
from .faiss_index import add_embedding, search_similar
from .forms import CustomUserCreationForm, CustomAuthenticationForm, ProfileForm
from .utils import extract_and_update_profile

# ------------------------------
# Authentication Views
# ------------------------------
# chat/views.py

def register_view(request):
    if request.method == "POST":
        form = CustomUserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect("profile")
    else:
        form = CustomUserCreationForm()
    return render(request, "chat/register.html", {"form": form})

def login_view(request):
    if request.method == "POST":
        form = CustomAuthenticationForm(data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            return redirect("profile")
    else:
        form = CustomAuthenticationForm()
    return render(request, "chat/login.html", {"form": form})

def logout_view(request):
    logout(request)
    return redirect("login")

@login_required
def profile_view(request):
    if request.method == "POST":
        form = ProfileForm(request.POST, request.FILES, instance=request.user)
        if form.is_valid():
            form.save()
            return redirect("profile")
    else:
        form = ProfileForm(instance=request.user)
    return render(request, "chat/profile.html", {"user": request.user, "form": form})

# ------------------------------
# Global conversation memory
# ------------------------------
conversation_history = {}

def get_session_id(request_body: dict) -> str:
    """Session ID yoksa 'global' kullan"""
    sid = request_body.get("session_id")
    if isinstance(sid, str) and sid.strip():
        return sid.strip()
    return "global"

# ------------------------------
# Chunking utility
# ------------------------------
def smart_chunk_text(text, chunk_size=300, overlap=100):
    """Metni kelime bazında parçalara böler"""
    if len(text) <= chunk_size:
        return [{"text": text, "is_full": True, "length": len(text)}]

    chunks = []
    words = text.split()
    current_chunk = []
    current_length = 0

    for word in words:
        word_length = len(word) + 1
        if current_length + word_length <= chunk_size:
            current_chunk.append(word)
            current_length += word_length
        else:
            if current_chunk:
                chunk_text = " ".join(current_chunk)
                chunks.append({"text": chunk_text, "is_full": False, "length": len(chunk_text)})
                # Overlap
                overlap_word_count = max(1, overlap // 10)
                current_chunk = current_chunk[-overlap_word_count:]
                current_length = sum(len(w)+1 for w in current_chunk)
            current_chunk.append(word)
            current_length += word_length

    if current_chunk:
        chunk_text = " ".join(current_chunk)
        chunks.append({"text": chunk_text, "is_full": True, "length": len(chunk_text)})

    return chunks

# ------------------------------
# Embedding
# ------------------------------

def get_embedding(text: str):
    """OpenRouter Embeddings üretir"""
    try:
        url = "https://openrouter.ai/api/v1/embeddings"
        payload = {
            "model": "openai/text-embedding-3-small",
            "input": text
        }
        headers = {
            "Authorization": f"Bearer {settings.OPENROUTER_API_KEY}",
            "Content-Type": "application/json"
        }
        resp = requests.post(url, json=payload, headers=headers, timeout=30)
        if resp.status_code == 200:
            data = resp.json()
            vec = data.get("data", [{}])[0].get("embedding")
            if isinstance(vec, list) and len(vec) > 0:
                return vec
    except Exception:
        pass
    return None

# ------------------------------
# Chat page
# ------------------------------
@login_required
def chat_page(request):
    return render(request, "chat/chat.html")

# ------------------------------
# Chat API
# ------------------------------
@login_required
@csrf_exempt
def chat_api(request):
    if request.method != "POST":
        return JsonResponse({"error": "Sadece POST kabul edilir"}, status=405)

    try:
        data = json.loads(request.body)
        user_msg = data.get("message", "")
        session_id = get_session_id(data)

        # Önce profil bilgi çıkarımı: kullanıcı profilini güncelle ve erken dön
        if user_msg:
            # Kullanıcı mesajını tek kayıt olarak sakla (erken dönüşte chunk akışını atlayacağız)
            user_msg_obj = Message.objects.create(
                user=request.user, is_ai=False, text=user_msg, session_id=session_id
            )
            profile_update = extract_and_update_profile(request.user, user_msg)
            if profile_update:
                # AI cevabı gibi kaydet ve hemen dön
                Message.objects.create(
                    user=request.user, is_ai=True, text=profile_update, session_id=session_id
                )
                return JsonResponse({"reply": profile_update, "profile_updated": True})

        # Chunklama
        use_chunking = data.get("chunking", True)
        chunk_size = data.get("chunk_size", 300)
        overlap_size = data.get("overlap", 100)
        user_chunks = smart_chunk_text(user_msg, chunk_size, overlap_size) if use_chunking else [{"text": user_msg, "is_full": True, "length": len(user_msg)}]

        # DB geçmiş (aynı kullanıcı ve oturum)
        last_msgs = list(
            Message.objects
            .filter(session_id=session_id, user=request.user)
            .order_by("timestamp")
            .values("is_ai", "text")
        )

        # RAG context (aynı kullanıcı verisi içinden)
        all_context_snippets = []
        for chunk in user_chunks:
            query_emb = get_embedding(chunk["text"])
            if query_emb:
                similar_ids = search_similar(query_emb, top_k=3)
                if similar_ids:
                    qs = (
                        Message.objects
                        .filter(id__in=similar_ids, user=request.user)
                        .values("is_ai", "text")
                    )
                    for item in qs:
                        role = "AI" if item["is_ai"] else "User"
                        all_context_snippets.append(f"[{role}] {item['text']}")
        rag_context = "\n".join(f"- {s}" for s in all_context_snippets[:8]) if all_context_snippets else ""

        # Mesajları kaydet ve embedding üret (User mesajları)
        for chunk in user_chunks:
            msg_obj = Message.objects.create(user=request.user, is_ai=False, text=chunk["text"], session_id=session_id)
            emb = get_embedding(chunk["text"])
            if emb:
                msg_obj.embedding = np.array(emb, dtype=np.float32).tobytes()
                msg_obj.save(update_fields=["embedding"])
                add_embedding(np.array(emb, dtype=np.float32), str(msg_obj.id))

        # System mesajı
        system_message = "Sen bir AI asistansın. Kullanıcı mesajını parçalara ayırıp işliyorsun."
        if rag_context:
            system_message += f"\nİlgili bağlam:\n{rag_context}"

        # API mesajları
        messages_for_api = [{"role": "system", "content": system_message.strip()}]
        for item in last_msgs:
            messages_for_api.append({"role": ("assistant" if item["is_ai"] else "user"), "content": item["text"]})
        for i, chunk in enumerate(user_chunks):
            # Model'e sadece ham parça metnini gönder (etiket ekleme)
            messages_for_api.append({"role": "user", "content": chunk['text']})

        # OpenRouter / Gemini API çağrısı
        response = requests.post(
            "https://openrouter.ai/api/v1/chat/completions",
            headers={"Authorization": f"Bearer {settings.OPENROUTER_API_KEY}", "Content-Type": "application/json"},
            json={"model": "google/gemini-2.5-flash", "messages": messages_for_api, "temperature": 0.7, "max_tokens": 1000},
            timeout=45
        )

        if response.status_code == 200:
            result = response.json()
            ai_response = result['choices'][0]['message']['content']

            # AI cevabını chunkla ve kaydet
            ai_chunks = smart_chunk_text(ai_response, chunk_size, overlap_size) if len(ai_response) > chunk_size else [{"text": ai_response, "is_full": True, "length": len(ai_response)}]
            for chunk in ai_chunks:
                ai_msg_obj = Message.objects.create(user=request.user, is_ai=True, text=chunk["text"], session_id=session_id)
                emb = get_embedding(chunk["text"])
                if emb:
                    ai_msg_obj.embedding = np.array(emb, dtype=np.float32).tobytes()
                    ai_msg_obj.save(update_fields=["embedding"])
                    add_embedding(np.array(emb, dtype=np.float32), str(ai_msg_obj.id))

            return JsonResponse({"reply": ai_response, "chunk_info": {"user_chunks": len(user_chunks), "ai_chunks": len(ai_chunks)}})

        else:
            return JsonResponse({"reply": "API hatası oluştu, mesaj kaydedildi."})

    except Exception as e:
        print(f"Hata: {e}")
        return JsonResponse({"reply": "Teknik bir sorun oluştu, mesaj alındı."})
