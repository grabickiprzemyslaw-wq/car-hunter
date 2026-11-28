import json
import os
from datetime import datetime, timezone
from playwright.sync_api import sync_playwright
import config
import database
from scorer import score_car
from notifier import send_telegram_alert
from scrapers.otomoto import scrape_otomoto
from scrapers.autoplac import scrape_autoplac
from scrapers.olx import scrape_olx
from scrapers.extra_portals import scrape_extra_portals

CARS_JSON_PATH = "cars.json"
NON_KOMBI_WORDS = ("limousine", "sedan", "coupe", "coupé", "cabrio", "hatchback", "liftback", "suv", "sportback")
KOMBI_WORDS = ("kombi", "avant", "touring", "sportbrake", "estate", "variant", "t-modell", "shooting brake")


def is_obviously_not_kombi(title: str) -> bool:
    t = (title or "").lower()
    if any(w in t for w in KOMBI_WORDS):
        return False
    return any(w in t for w in NON_KOMBI_WORDS)


def load_cars_json() -> list[dict]:
    if not os.path.exists(CARS_JSON_PATH):
        return []
    try:
        with open(CARS_JSON_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data.get("cars", []) if isinstance(data, dict) else []
    except Exception:
        return []


def save_cars_json(cars_list: list[dict]) -> None:
    payload = {
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "cars": cars_list[:500],
    }
    with open(CARS_JSON_PATH, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)


def main():
    database.init_db()
    all_new_cars = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/130.0.0.0 Safari/537.36"
            ),
            locale="pl-PL",
        )
        page = context.new_page()

        print("Skanuję Otomoto...")
        all_new_cars += scrape_otomoto(page, config.SEARCH_URLS["otomoto"], database.is_seen)

        print("Skanuję Autoplac...")
        all_new_cars += scrape_autoplac(page, config.SEARCH_URLS["autoplac"], database.is_seen)

        print("Skanuję OLX...")
        all_new_cars += scrape_olx(page, config.SEARCH_URLS["olx"], database.is_seen)

        all_new_cars += scrape_extra_portals(page, database.is_seen)

        browser.close()

    print(f"Znaleziono {len(all_new_cars)} nowych ogłoszeń do oceny.")

    existing_cars = load_cars_json()
    cars_by_url = {c["url"]: c for c in existing_cars if c.get("url")}

    for car in all_new_cars:
        if is_obviously_not_kombi(car.get("title", "")):
            print(f"[ODRZUCENIE PRZED AI] {car['title']} (nie kombi)")
            database.mark_seen(
                url=car["url"],
                source=car["source"],
                title=car["title"],
                price=car.get("price", 0),
                score=-1,
            )
            continue

        score, ai_details = score_car(car)

        red_flags = ai_details.get("red_flags", []) or []
        if "Błąd analizy AI" in red_flags:
            print(f"[AI 503/BŁĄD - ponowię później] {car['title']}")
            continue

        database.mark_seen(
            url=car["url"],
            source=car["source"],
            title=car["title"],
            price=car.get("price", 0),
            score=score,
        )

        if score >= 0:
            power_hp = ai_details.get("real_power_hp") or car.get("power_hp", 0)
            cars_by_url[car["url"]] = {
                "url": car["url"],
                "source": car.get("source", "Inne"),
                "title": car.get("title", "Bez tytułu"),
                "price": car.get("price", 0) or 0,
                "year": car.get("year", 0) or 0,
                "mileage": car.get("mileage", 0) or 0,
                "power_hp": power_hp or 0,
                "score": score,
                "fv23": bool(ai_details.get("fv23", False)),
                "acoustic_glass": bool(ai_details.get("acoustic_glass", False)),
                "is_accident_free": bool(ai_details.get("is_accident_free", True)),
                "polish_origin_or_aso": bool(ai_details.get("polish_origin_or_aso", False)),
                "red_flags": red_flags,
                "summary": ai_details.get("summary", ""),
                "added_at": datetime.now(timezone.utc).isoformat(),
            }

        if score >= config.MIN_SCORE_TO_NOTIFY:
            print(f"[ALERT {score}/100] {car['title']}")
            send_telegram_alert(car, score, ai_details)
        else:
            print(f"[POMINIĘTO {score}] {car['title']} ({ai_details.get('reason', 'niska ocena')})")

    merged_cars = sorted(
        cars_by_url.values(),
        key=lambda x: (x.get("added_at", ""), x.get("score", 0)),
        reverse=True,
    )
    save_cars_json(merged_cars)
    print(f"Zapisano {len(merged_cars)} ofert w {CARS_JSON_PATH}.")


if __name__ == "__main__":
    main()
