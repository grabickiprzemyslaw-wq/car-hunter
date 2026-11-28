import re
import time
import random
from bs4 import BeautifulSoup


def _clean_int(text: str) -> int:
    digits = re.sub(r"\D", "", text or "")
    return int(digits) if digits else 0


def scrape_otomoto(page, urls: list[str], seen_checker) -> list[dict]:
    results = []
    for search_url in urls:
        try:
            page.goto(search_url, wait_until="domcontentloaded", timeout=30000)
            page.wait_for_timeout(2500)
            soup = BeautifulSoup(page.content(), "html.parser")

            # Wyciągnięcie linków do pojedynczych ogłoszeń
            links = set()
            for a in soup.select('a[href*="/osobowe/oferta/"]'):
                href = a.get("href", "").split("?")[0]
                if href.startswith("http"):
                    links.add(href)

            # Sprawdzamy max 10 najnowszych z każdego wyszukiwania dziennie
            for url in list(links)[:10]:
                if seen_checker(url):
                    continue

                time.sleep(random.uniform(2, 4))
                page.goto(url, wait_until="domcontentloaded", timeout=30000)
                page.wait_for_timeout(1500)
                detail_soup = BeautifulSoup(page.content(), "html.parser")

                title_el = detail_soup.find("h1")
                title = title_el.get_text(strip=True) if title_el else "Ogłoszenie Otomoto"
                full_text = detail_soup.get_text(" ", strip=True)

                # Wyciąganie ceny, rocznika, przebiegu z tekstu strony
                price_match = re.search(r"(\d[\d\s]{3,7})\s*PLN", full_text)
                year_match = re.search(r"Rok produkcji\s*(20\d{2})", full_text)
                power_match = re.search(r"Moc\s*(\d{3})\s*KM", full_text)
                mileage_match = re.search(r"Przebieg\s*([\d\s]+)\s*km", full_text)

                results.append({
                    "source": "otomoto",
                    "url": url,
                    "title": title,
                    "price": _clean_int(price_match.group(1)) if price_match else 0,
                    "year": int(year_match.group(1)) if year_match else 0,
                    "power_hp": int(power_match.group(1)) if power_match else 0,
                    "mileage": _clean_int(mileage_match.group(1)) if mileage_match else 0,
                    "description": full_text,
                })
        except Exception as e:
            print(f"[Otomoto Error] {search_url}: {e}")
    return results
