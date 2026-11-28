from playwright.sync_api import sync_playwright
import config
import database
from scorer import score_car
from notifier import send_telegram_alert
from scrapers.otomoto import scrape_otomoto
from scrapers.autoplac import scrape_autoplac
from scrapers.olx import scrape_olx
from scrapers.extra_portals import scrape_extra_portals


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

    for car in all_new_cars:
        score, ai_details = score_car(car)
        database.mark_seen(
            url=car["url"],
            source=car["source"],
            title=car["title"],
            price=car.get("price", 0),
            score=score,
        )

        if score >= config.MIN_SCORE_TO_NOTIFY:
            print(f"[ALERT {score}/100] {car['title']}")
            send_telegram_alert(car, score, ai_details)
        else:
            print(f"[POMINIĘTO {score}] {car['title']} ({ai_details.get('reason', 'niska ocena')})")


if __name__ == "__main__":
    main()
