import json
import os
from datetime import datetime, timedelta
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
MAX_STALE_HOURS = 24
EXCLUDED_BRANDS = ["volkswagen", "vw ", "skoda", "škoda", "ford"]
EXCLUDED_BODIES = ["limousine", "sedan", "cabrio", "kabriolet", "coupe", "coupé", "roadster"]


def load_cars_json() -> dict:
    if not os.path.exists(CARS_JSON_PATH):
        return {}
    try:
        with open(CARS_JSON_PATH, "r", encoding="utf-8") as f:
            items = json.load(f)
        return {item["url"]: item for item in items if "url" in item}
    except Exception:
        return {}


def prune_stale_cars(cars_map: dict, max_age_hours: int = MAX_STALE_HOURS) -> dict:
    cutoff = datetime.now() - timedelta(hours=max_age_hours)
    fresh = {}
    for url, item in cars_map.items():
        stamp = item.get("last_seen") or item.get("added_at")
        if not stamp:
            continue
        try:
            dt = datetime.fromisoformat(stamp)
            if len(stamp) == 10:
                dt = datetime.strptime(stamp, "%Y-%m-%d")
            if dt >= cutoff:
                fresh[url] = item
        except Exception:
            fresh[url] = item
    return fresh


def save_cars_json(cars_map: dict):
    cleaned = prune_stale_cars(cars_map)
    items = list(cleaned.values())
    items.sort(
        key=lambda x: (x.get("last_seen", ""), x.get("added_at", ""), x.get("score", 0)),
        reverse=True,
    )
    with open(CARS_JSON_PATH, "w", encoding="utf-8") as f:
        json.dump(items[:600], f, ensure_ascii=False, indent=2)


def passes_pre_filter(car: dict) -> tuple[bool, str]:
    title_l = car.get("title", "").lower()
    if any(b in title_l for b in EXCLUDED_BRANDS):
        return False, "wykluczona marka"
    if any(body in title_l for body in EXCLUDED_BODIES):
        return False, "nadwozie nie-kombi"
    price = car.get("price", 0) or 0
    if price > 105000:
        return False, f"za drogie ({price} zł)"
    year = car.get("year", 0) or 0
    if 0 < year < 2014:
        return False, f"za stare ({year})"
    power = car.get("power_hp", 0) or 0
    if 0 < power < 185:
        return False, f"za słabe ({power} KM)"
    return True, ""


def main():
    database.init_db()
    cars_map = load_cars_json()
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

    print(f"Znaleziono {len(all_new_cars)} nowych ogłoszeń.")
    now_iso = datetime.now().isoformat(timespec="seconds")
    today_str = datetime.now().strftime("%Y-%m-%d")

    seen_urls_in_scan = {c.get("url") for c in all_new_cars if c.get("url")}
    for url in seen_urls_in_scan:
        if url in cars_map:
            cars_map[url]["last_seen"] = now_iso

    for car in all_new_cars:
        ok, reason = passes_pre_filter(car)
        if not ok:
            print(f"[ODRZUCONO PRZED AI] {car['title']} ({reason})")
            database.mark_seen(
                url=car["url"],
                source=car["source"],
                title=car["title"],
                price=car.get("price", 0),
                score=0,
            )
            continue

        score, ai_details = score_car(car)

        if "Błąd analizy AI" in ai_details.get("red_flags", []):
            print(f"[BŁĄD AI - ponowię w kolejnym skanie] {car['title']}")
            continue

        database.mark_seen(
            url=car["url"],
            source=car["source"],
            title=car["title"],
            price=car.get("price", 0),
            score=score,
        )

        final_power = ai_details.get("real_power_hp") or car.get("power_hp", 0) or 0
        existing = cars_map.get(car["url"], {})
        cars_map[car["url"]] = {
            "url": car["url"],
            "source": car.get("source", "Inne"),
            "title": car.get("title", "Brak tytułu"),
            "price": car.get("price", 0) or 0,
            "year": car.get("year", 0) or 0,
            "mileage": car.get("mileage", 0) or 0,
            "power_hp": final_power,
            "score": score,
            "fv23": bool(ai_details.get("fv23", False)),
            "acoustic_glass": bool(ai_details.get("acoustic_glass", False)),
            "is_accident_free": bool(ai_details.get("is_accident_free", True)),
            "polish_origin_or_aso": bool(ai_details.get("polish_origin_or_aso", False)),
            "red_flags": ai_details.get("red_flags", []),
            "summary": ai_details.get("summary", ""),
            "added_at": existing.get("added_at", today_str),
            "last_seen": now_iso,
        }
        save_cars_json(cars_map)

        if score >= config.MIN_SCORE_TO_NOTIFY:
            print(f"[ALERT {score}/100] {car['title']}")
            send_telegram_alert(car, score, ai_details)
        else:
            print(f"[ZAPISANO NA STRONĘ {score}/100] {car['title']}")

    save_cars_json(cars_map)
    print(f"Zapisano łącznie {len(cars_map)} ofert w {CARS_JSON_PATH}.")


if __name__ == "__main__":
    main()
