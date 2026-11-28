import re
import time
import random
from bs4 import BeautifulSoup


def _clean_int(text: str) -> int:
    digits = re.sub(r"\D", "", text or "")
    return int(digits) if digits else 0


def scrape_autoplac(page, urls: list[str], seen_checker) -> list[dict]:
    results = []
    for search_url in urls:
        try:
            page.goto(search_url, wait_until="domcontentloaded", timeout=30000)
            page.wait_for_timeout(2500)
            soup = BeautifulSoup(page.content(), "html.parser")

            links = set()
            for a in soup.select('a[href*="/oferta/"]'):
                href = a.get("href", "").split("?")[0]
                if href.startswith("/"):
                    href = "https://autoplac.pl" + href
                if "autoplac.pl/oferta/" in href:
                    links.add(href)

            for url in list(links)[:10]:
                if seen_checker(url):
                    continue

                time.sleep(random.uniform(2, 4))
                page.goto(url, wait_until="domcontentloaded", timeout=30000)
                page.wait_for_timeout(1500)
                detail_soup = BeautifulSoup(page.content(), "html.parser")

                title_el = detail_soup.find("h1")
                title = title_el.get_text(strip=True) if title_el else "Ogłoszenie Autoplac"
                full_text = detail_soup.get_text(" ", strip=True)

                price_match = re.search(r"(\d[\d\s]{3,7})\s*zł", full_text)
                year_match = re.search(r"(201[4-9]|202[0-6])", full_text)
                power_match = re.search(r"(\d{3})\s*KM", full_text)
                mileage_match = re.search(r"([\d\s]{4,9})\s*km", full_text)

                results.append({
                    "source": "autoplac",
                    "url": url,
                    "title": title,
                    "price": _clean_int(price_match.group(1)) if price_match else 0,
                    "year": int(year_match.group(1)) if year_match else 0,
                    "power_hp": int(power_match.group(1)) if power_match else 0,
                    "mileage": _clean_int(mileage_match.group(1)) if mileage_match else 0,
                    "description": full_text,
                })
        except Exception as e:
            print(f"[Autoplac Error] {search_url}: {e}")
    return results
