import requests
import config


def send_telegram_alert(car: dict, score: int, ai: dict):
    fv_badge = "✅ FV 23%" if ai.get("fv23") else "❌ Brak FV23%"
    glass_badge = "✅ Szyby akustyczne/klejone" if ai.get("acoustic_glass") else "➖ Brak info o szybach"
    flags = ", ".join(ai.get("red_flags", [])) or "Brak"

    emoji = "🔥" if score >= 80 else ("⭐" if score >= 65 else "🚗")

    text = (
        f"{emoji} <b>Ocena: {score}/100</b> | {car['source'].upper()}\n"
        f"<b>{car['title']}</b>\n\n"
        f"💰 <b>Cena:</b> {car.get('price', '?'):,} zł\n"
        f"📅 <b>Rok:</b> {car.get('year', '?')} | ⚡ <b>Moc:</b> {car.get('power_hp', '?')} KM | 🛣 <b>Przebieg:</b> {car.get('mileage', '?')} km\n\n"
        f"{fv_badge}\n"
        f"{glass_badge}\n"
        f"⚠️ <b>Uwagi:</b> {flags}\n\n"
        f"🤖 <i>{ai.get('summary', '')}</i>\n\n"
        f"🔗 <a href=\"{car['url']}\">Zobacz ogłoszenie</a>"
    ).replace(",", " ")

    url = f"https://api.telegram.org/bot{config.TELEGRAM_BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id": config.TELEGRAM_CHAT_ID,
        "text": text,
        "parse_mode": "HTML",
        "disable_web_page_preview": False,
    }
    resp = requests.post(url, json=payload, timeout=15)
    if not resp.ok:
        print(f"[Telegram Error] {resp.status_code}: {resp.text}")
