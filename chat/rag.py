# chat/rag.py
from .faiss_index import search_similar
# Eğer embedding üretmek için OpenAI veya sentence-transformers kullanıyorsan import et
from openai import OpenAI
import numpy as np

client = OpenAI(api_key="YOUR_API_KEY")  # kendi API anahtarını kullan

DIM = 1536

def get_embedding(text: str) -> np.ndarray:
    """OpenAI embeddings ile metni vektöre çevir."""
    response = client.embeddings.create(
        model="text-embedding-3-small",
        input=text
    )
    return np.array(response.data[0].embedding, dtype=np.float32)

def rag_response(query: str):
    """Sorguya en yakın öğeleri FAISS üzerinden getir."""
    embedding = get_embedding(query)
    similar_ids = search_similar(embedding, top_k=5)
    return {
        "query": query,
        "similar_ids": similar_ids
    }
