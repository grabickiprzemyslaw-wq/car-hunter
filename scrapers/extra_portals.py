import re
from urllib.parse import urljoin


PORTALS = [
    {
        "name": "AAA Auto",
        "base_url": "https://www.aaaauto.pl",
        "search_url": "https://www.aaaauto.pl/pl/cars.php?body=combi&price_to=100000&year_from=2014&power_from=190",
        "must_contain": ["car.html", "/id="],
    },
    {
        "name": "Arval AutoSelect",
        "base_url": "https://autoselect.arval.pl",
        "search_url": "https://autoselect.arval.pl/samochody-uzywane?bodyType=kombi&priceMax=100000",
        "must_contain": ["/samochody-uzywane/", "/oferta/", "/pojazd/"],
    },
    {
        "name": "Automarket",
        "base_url": "https://automarket.pl",
        "search_url": "https://automarket.pl/samochody-uzywane?bodyType=kombi&priceTo=100000",
        "must_contain": ["/samochod/", "/oferta/", "/samochody-uzywane/"],
    },
    {
        "name": "Superauto",
        "base_url": "https://www.superauto.pl",
        "search_url": "https://www.superauto.pl/samochody-uzywane?nadwozie=kombi&cena_do=100000",
        "must_contain": ["/samochody-uzywane/", "/oferta/"],
    },
    {
        "name": "Vehis",
        "base_url": "https://vehis.pl",
        "search_url": "https://vehis.pl/samochody-uzywane?body_type=kombi&price_to=100000",
        "must_contain": ["/samochod/", "/oferta/", "/samochody-uzywane/"],
    },
]


def _extract_int(pattern: str, text: str, default: int = 0) -> int:
    match = re.search(pattern, text, re.IGNORECASE)
    if not match:
        return default
    digits = re.sub(r"\D", "", match.group(1))
    return int(digits) if digits else default


def scrape_extra_portals(page, is_seen_fn, max_per_portal: int = 25) -> list[dict]:
    results = []
    seen_in_run = set()

    for portal in PORTALS:
        name = portal["name"]
        base_url = portal["base_url"]
        search_url = portal["search_url"]
        search_base = search_url.split("?")[0].rstrip("/")

        print(f"Skanuję {name}...")
        try:
            page.goto(search_url, wait_until="domcontentloaded", timeout=30000)
            page.wait_for_timeout(3500)

            links = page.eval_on_selector_all(
                "a[href]",
                "els => els.map(e => e.getAttribute('href'))"
            )

            car_urls = []
            for href in links:
                if not href:
                    continue
                full_url = urljoin(base_url, href).split("#")[0]
                clean_url = full_url.split("?")[0].rstrip("/")

                if base_url.replace("https://", "").replace("www.", "") not in full_url:
                    continue
                if clean_url == search_base or len(clean_url) <= len(search_base) + 3:
                    continue
                if not any(part in full_url for part in portal["must_contain"]):
                    continue

                if full_url not in seen_in_run and not is_seen_fn(full_url):
                    seen_in_run.add(full_url)
                    car_urls.append(full_url)

            print(f"[{name}] Znaleziono {len(car_urls)} nowych linków (sprawdzam max {max_per_portal}).")

            for car_url in car_urls[:max_per_portal]:
                try:
                    page.goto(car_url, wait_until="domcontentloaded", timeout=25000)
                    page.wait_for_timeout(1500)

                    title_el = page.query_selector("h1")
                    title = title_el.inner_text().strip() if title_el else f"{name} oferta"
                    body_text = page.inner_text("body")

                    price = _extract_int(r"(\d[\d\s]{3,8})\s*(?:zł|PLN)", body_text)
                    year = _extract_int(
                        r"(?:Rok produkcji|Rocznik|Pierwsza rejestracja)[^\d]{0,20}(20\d{2})",
                        body_text,
                    )
                    if not year:
                        year = _extract_int(r"\b(201[4-9]|202\d)\b", title + " " + body_text[:600])
                    mileage = _extract_int(r"(\d[\d\s]{2,7})\s*km\b", body_text)
                    power_hp = _extract_int(r"(\d{2,3})\s*(?:KM|HP)\b", body_text)
                    if not power_hp:
                        kw = _extract_int(r"(\d{2,3})\s*kW\b", body_text)
                        if kw:
                            power_hp = round(kw * 1.3596)

                    results.append({
                        "url": car_url,
                        "source": name,
                        "title": title,
                        "price": price,
                        "year": year,
                        "mileage": mileage,
                        "power_hp": power_hp,
                        "description": body_text[:6000],
                    })
                except Exception as e:
                    print(f"[{name} błąd oferty] {car_url}: {e}")
        except Exception as e:
            print(f"[{name} błąd listy] {search_url}: {e}")

    return results
