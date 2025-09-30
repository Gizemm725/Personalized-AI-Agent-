import re

TR_WORD = r"[a-zçğıöşüA-ZÇĞİÖŞÜ]+"

def _sanitize_word(w: str) -> str:
    w = (w or "").strip()
    # İlk harfi büyük, diğerleri küçük (Türkçe basit normalize)
    if not w:
        return w
    return w[0].upper() + w[1:].lower()

def update_user_bio_from_profile(user):
    """Kullanıcının mevcut profil alanlarından kısa bir 'hakkımda' üretir ve kaydeder."""
    parts = []
    if user.first_name or user.last_name:
        full = " ".join(filter(None, [user.first_name, user.last_name]))
        if full:
            parts.append(f"Ben {full}.")
    if getattr(user, 'favorite_color', None):
        parts.append(f"Sevdiğim renk {user.favorite_color}.")
    if getattr(user, 'favorite_food', None):
        parts.append(f"Sevdiğim yemek {user.favorite_food}.")
    if getattr(user, 'favorite_animal', None):
        parts.append(f"Sevdiğim hayvan {user.favorite_animal}.")
    # Mevcut bio'yu tamamen ezmek yerine, bu özet cümleyi güncel tutalım
    summary = " ".join(parts).strip()
    if summary:
        user.bio = summary
        user.save(update_fields=["bio"])

def extract_and_update_profile(user, text):
    text_lower = (text or "").strip().lower()

    # Daha esnek desenler
    color_match = re.search(rf"(?:en sevdiğim renk|favori rengim|renk(?:\s*:?))\s+({TR_WORD})", text_lower)
    if color_match:
        user.favorite_color = color_match.group(1)
        user.save(update_fields=["favorite_color"]) 
        update_user_bio_from_profile(user)
        return f"Profiline sevdiğin renk olarak '{user.favorite_color}' kaydettim. 🌈"

    food_match = re.search(rf"(?:en sevdiğim yemek|favori yemeğim|yemek(?:\s*:?))\s+([{TR_WORD}\s]+)", text_lower)
    if food_match:
        user.favorite_food = food_match.group(1).strip()
        user.save(update_fields=["favorite_food"]) 
        update_user_bio_from_profile(user)
        return f"Profiline sevdiğin yemek olarak '{user.favorite_food}' kaydettim. 🍽️"

    animal_match = re.search(rf"(?:en sevdiğim hayvan|favori hayvanım|hayvan(?:\s*:?))\s+({TR_WORD})", text_lower)
    if animal_match:
        user.favorite_animal = animal_match.group(1)
        user.save(update_fields=["favorite_animal"]) 
        update_user_bio_from_profile(user)
        return f"Profiline sevdiğin hayvan olarak '{user.favorite_animal}' kaydettim. 🐾"

    # İsim / Soyisim çıkarımı
    # Ör: "adım Ahmet", "ismim Ayşe", "ben Ahmet Yılmaz", "soyadım Yılmaz", "soyisim: Demir"
    name_updated = False
    messages = []

    name_match = re.search(rf"\b(?:adim|adım|ismim|ben)\s+(({TR_WORD})(?:\s+{TR_WORD})?)\b", text_lower)
    if name_match:
        full = name_match.group(1).strip()
        parts = full.split()
        if len(parts) == 1:
            user.first_name = _sanitize_word(parts[0])
            user.save(update_fields=["first_name"]) 
            messages.append(f"Adını '{user.first_name}' olarak kaydettim.")
            name_updated = True
        elif len(parts) >= 2:
            user.first_name = _sanitize_word(parts[0])
            user.last_name = _sanitize_word(parts[-1])
            user.save(update_fields=["first_name", "last_name"]) 
            messages.append(f"Adını '{user.first_name} {user.last_name}' olarak kaydettim.")
            name_updated = True

    surname_match = re.search(rf"\b(?:soyadim|soyadım|soyisim|soy ismi|soyadı|soyadi)\s*:?\s+({TR_WORD})\b", text_lower)
    if surname_match:
        user.last_name = _sanitize_word(surname_match.group(1))
        user.save(update_fields=["last_name"]) 
        messages.append(f"Soyadını '{user.last_name}' olarak kaydettim.")
        name_updated = True

    if name_updated:
        update_user_bio_from_profile(user)
        return " ".join(messages)

    # Tek kelimelik renk girişi (ör. sadece "mavi") için basit sözlük tabanlı sezgi
    color_lexicon = {
        "mavi", "kırmızı", "yeşil", "sarı", "mor", "turuncu", "siyah", "beyaz", "pembe",
        "lacivert", "kahverengi", "gri", "turkuaz", "eflatun", "bej", "krem"
    }
    if text_lower in color_lexicon:
        user.favorite_color = text_lower
        user.save(update_fields=["favorite_color"]) 
        update_user_bio_from_profile(user)
        return f"Profiline sevdiğin renk olarak '{user.favorite_color}' kaydettim. 🌈"

    return None
