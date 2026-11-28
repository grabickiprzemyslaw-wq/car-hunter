import json
from google import genai
from google.genai import types
import config

client = genai.Client(api_key=config.GEMINI_API_KEY)


def analyze_with_ai(car: dict) -> dict:
    """Analizuje pełny opis ogłoszenia pod kątem szyb akustycznych, FV23% i red flagów."""
    prompt = f"""
Przeanalizuj poniższe ogłoszenie samochodowe. Zwróć WYŁĄCZNIE poprawny JSON zgodny ze schematem.

Tytuł: {car.get('title')}
Cena: {car.get('price')} zł
Rocznik: {car.get('year')}
Moc: {car.get('power_hp')} KM
Przebieg: {car.get('mileage')} km
Opis i wyposażenie:
{car.get('description', '')[:6000]}

Zasady analizy:
1. "fv23": true TYLKO jeśli sprzedający wystawia pełną fakturę VAT 23% (NIE VAT marża, NIE umowa kupna-sprzedaży).
2. "acoustic_glass": true jeśli w opisie lub wyposażeniu są podwójne szyby, szyby akustyczne, klejone, laminowane, dźwiękochłonne lub pakiet wyciszenia.
3. "is_accident_free": false jeśli opis sugeruje szkodę, kolizję, import powypadkowy z USA/Kanady, uszkodzenie lub "do poprawek blacharskich".
4. "real_power_hp": wyciągnij moc w KM jako liczbę całkowitą (jeśli podana w opisie, a brakuje jej wyżej).
5. "red_flags": krótka lista (max 3) podejrzanych rzeczy (np. "import z USA", "brak VIN", "VAT marża zamiast 23%").
6. "summary": maksymalnie 2 konkretne zdania oceny oferty dla kupującego.

Zwróć JSON:
{{
  "fv23": bool,
  "acoustic_glass": bool,
  "is_accident_free": bool,
  "real_power_hp": int,
  "polish_origin_or_aso": bool,
  "red_flags": ["..."],
  "summary": "..."
}}
"""
    try:
        if not hasattr(client, "_cached_model"):
            candidates = [
                m.name.replace("models/", "")
                for m in client.models.list()
                if "flash" in m.name and not any(x in m.name for x in ["2.5", "2.0", "1.5", "audio", "image", "tts"])
            ]
            candidates.append("gemini-flash-latest")
            for cand in candidates:
                try:
                    client.models.generate_content(model=cand, contents="ok")
                    client._cached_model = cand
                    print(f"[AI] Działający model: {cand}")
                    break
                except Exception:
                    continue
        response = client.models.generate_content(
            model=client._cached_model,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                temperature=0.1,
            ),
        )
        return json.loads(response.text)
    except Exception as e:
        print(f"[AI Error] {e}")
        return {
            "fv23": False,
            "acoustic_glass": False,
            "is_accident_free": True,
            "real_power_hp": car.get("power_hp", 0),
            "polish_origin_or_aso": False,
            "red_flags": ["Błąd analizy AI"],
            "summary": "Nie udało się przeanalizować opisu przez AI.",
        }


def score_car(car: dict) -> tuple[int, dict]:
    """Zwraca (punkty 0-100, szczegóły AI). Zwraca -1 jeśli auto odpada na twardych filtrach."""
    title_lower = car.get("title", "").lower()

    # 1. Twarde wykluczenia marek
    if any(brand in title_lower for brand in config.EXCLUDED_BRANDS):
        return -1, {"reason": "Wykluczona marka"}

    price = car.get("price", 0)
    year = car.get("year", 0)
    if price and price > config.MAX_PRICE:
        return -1, {"reason": "Powyżej budżetu"}
    if year and year < config.MIN_YEAR:
        return -1, {"reason": "Rocznik poniżej 2014"}

    # 2. Analiza opisu przez Gemini
    ai = analyze_with_ai(car)

    power = max(car.get("power_hp", 0), ai.get("real_power_hp", 0))
    if power and power < config.MIN_POWER_HP:
        return -1, {"reason": f"Za mała moc ({power} KM)"}

    if not ai.get("is_accident_free", True):
        return -1, {"reason": "Wykryto szkodę/wypadek w opisie"}

    # 3. Punktacja (0-100)
    score = 20  # Baza za spełnienie twardych wymagań

    # Moc (max +25)
    if power >= 300:
        score += 25
    elif power >= 260:
        score += 18
    elif power >= 220:
        score += 12
    else:
        score += 5

    # Twoje kluczowe plusy
    if ai.get("fv23"):
        score += 25
    if ai.get("acoustic_glass"):
        score += 25

    # Pochodzenie / ASO
    if ai.get("polish_origin_or_aso"):
        score += 10

    # Kary za red flags
    red_flags = ai.get("red_flags", [])
    score -= min(len(red_flags) * 10, 30)

    final_score = max(0, min(100, score))
    car["power_hp"] = power
    return final_score, ai
