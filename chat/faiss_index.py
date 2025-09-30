# chat/faiss_index.py
import faiss
import numpy as np
import pickle
import os

DIM = 1536  # embedding boyutu (openai/text-embedding-3-small)

# Proje köküne göre daha stabil bir yol: bu dosyanın bulunduğu klasör
_BASE_DIR = os.path.dirname(os.path.abspath(__file__))
INDEX_FILE = os.path.join(_BASE_DIR, "faiss_index.pkl")
META_FILE = os.path.join(_BASE_DIR, "faiss_meta.pkl")  # ID eşlemesi


def _new_index():
    return faiss.IndexFlatL2(DIM)


def _load_index():
    # Bozuk pickle veya farklı DIM durumlarını yakala
    if not os.path.exists(INDEX_FILE):
        return _new_index()
    try:
        with open(INDEX_FILE, "rb") as f:
            idx = pickle.load(f)
        # DIM uyumluluğu kontrolü
        if not hasattr(idx, 'd') or int(getattr(idx, 'd', DIM)) != int(DIM):
            return _new_index()
        return idx
    except Exception:
        return _new_index()


def _load_meta():
    if not os.path.exists(META_FILE):
        return []
    try:
        with open(META_FILE, "rb") as f:
            return pickle.load(f)
    except Exception:
        return []


# Index ve id_list'i yükle
index = _load_index()
id_list = _load_meta()


def _persist():
    """Indeks ve ID listesini diske yaz."""
    try:
        with open(INDEX_FILE, "wb") as f:
            pickle.dump(index, f)
        with open(META_FILE, "wb") as f:
            pickle.dump(id_list, f)
    except Exception:
        # Diske yazma hatalarını sessiz geç (servisi bozmasın)
        pass


def _is_dim_ok(vec: np.ndarray) -> bool:
    try:
        return vec.ndim == 2 and vec.shape[1] == DIM
    except Exception:
        return False


def add_embedding(embedding, item_id: str):
    """Tek bir embedding'i FAISS'e ekle ve eşleşen item_id'yi kalıcı sakla.
    embedding: List[float] veya np.ndarray (float32/float64)
    item_id: Message.id (str)
    """
    global index, id_list
    arr = np.array([embedding], dtype=np.float32)

    # Eğer mevcut index'in DIM'i farklıysa sıfırla
    try:
        current_d = int(getattr(index, 'd', DIM))
    except Exception:
        current_d = DIM
    if current_d != DIM:
        # Uyumsuzluk varsa yeni index başlat
        index = _new_index()
        id_list = []

    if not _is_dim_ok(arr):
        # Boyut hatalıysa ekleme yapma
        return

    try:
        index.add(arr)
        id_list.append(item_id)
        _persist()
    except Exception:
        # Eklemeyi bozma; ilerlemeye devam et
        pass


def search_similar(embedding, top_k=5):
    """Embedding'e en benzer top_k öğenin ID'lerini döndür."""
    if len(id_list) == 0:
        return []
    arr = np.array([embedding], dtype=np.float32)
    if not _is_dim_ok(arr):
        return []
    try:
        D, I = index.search(arr, top_k)
    except Exception:
        return []
    # I[0] FAISS iç indeks, bunu id_list üzerinden gerçek Message.id'ye çevir
    result_ids = []
    for idx in I[0]:
        if 0 <= idx < len(id_list):
            result_ids.append(id_list[idx])
    return result_ids


def size():
    return len(id_list)
