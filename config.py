import os

# Sekrety (wczytywane ze zmiennych środowiskowych / GitHub Secrets)
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "")

# Twarde limity
MAX_PRICE = 100_000
MIN_YEAR = 2014
MIN_POWER_HP = 190
MIN_SCORE_TO_NOTIFY = 45  # Wysyłaj na Telegram tylko sensowne oferty (0-100)

EXCLUDED_BRANDS = ["volkswagen", "vw", "skoda", "škoda", "ford"]

# Gotowe linki wyszukiwania (już z filtrami: kombi, >=2014, <=100k, >=190KM, nieuszkodzone)
SEARCH_URLS = {
    "otomoto": [
        "https://www.otomoto.pl/osobowe/audi/a6/seg-combi/od-2014?search%5Bfilter_float_price%3Ato%5D=100000&search%5Bfilter_float_engine_power%3Afrom%5D=190&search%5Bfilter_enum_damaged%5D=0&search%5Bfilter_enum_no_accident%5D=1&search%5Border%5D=created_at_first%3Adesc",
        "https://www.otomoto.pl/osobowe/bmw/seria-5/seg-combi/od-2014?search%5Bfilter_float_price%3Ato%5D=100000&search%5Bfilter_float_engine_power%3Afrom%5D=190&search%5Bfilter_enum_damaged%5D=0&search%5Bfilter_enum_no_accident%5D=1&search%5Border%5D=created_at_first%3Adesc",
        "https://www.otomoto.pl/osobowe/mercedes-benz/klasa-e/seg-combi/od-2014?search%5Bfilter_float_price%3Ato%5D=100000&search%5Bfilter_float_engine_power%3Afrom%5D=190&search%5Bfilter_enum_damaged%5D=0&search%5Bfilter_enum_no_accident%5D=1&search%5Border%5D=created_at_first%3Adesc",
        "https://www.otomoto.pl/osobowe/volvo/v90/od-2014?search%5Bfilter_float_price%3Ato%5D=100000&search%5Bfilter_float_engine_power%3Afrom%5D=190&search%5Bfilter_enum_damaged%5D=0&search%5Bfilter_enum_no_accident%5D=1&search%5Border%5D=created_at_first%3Adesc",
        "https://www.otomoto.pl/osobowe/jaguar/xf/seg-combi/od-2014?search%5Bfilter_float_price%3Ato%5D=100000&search%5Bfilter_float_engine_power%3Afrom%5D=190&search%5Bfilter_enum_damaged%5D=0&search%5Bfilter_enum_no_accident%5D=1&search%5Border%5D=created_at_first%3Adesc",
    ],
    "autoplac": [
        "https://autoplac.pl/oferty/samochody-osobowe/audi/a6?nadwozie=kombi&rokOd=2014&cenaDo=100000&mocOd=190",
        "https://autoplac.pl/oferty/samochody-osobowe/bmw/seria-5?nadwozie=kombi&rokOd=2014&cenaDo=100000&mocOd=190",
        "https://autoplac.pl/oferty/samochody-osobowe/mercedes-benz/klasa-e?nadwozie=kombi&rokOd=2014&cenaDo=100000&mocOd=190",
        "https://autoplac.pl/oferty/samochody-osobowe/volvo/v90?rokOd=2014&cenaDo=100000&mocOd=190",
        "https://autoplac.pl/oferty/samochody-osobowe/jaguar/xf?nadwozie=kombi&rokOd=2014&cenaDo=100000&mocOd=190",
    ],
    "olx": [
        "https://www.olx.pl/motoryzacja/samochody/audi/a6/?search%5Bfilter_enum_car_body%5D%5B0%5D=estate-car&search%5Bfilter_float_price:to%5D=100000&search%5Bfilter_float_year:from%5D=2014&search%5Bfilter_float_enginepower:from%5D=190&search%5Bfilter_enum_condition%5D%5B0%5D=notdamaged",
        "https://www.olx.pl/motoryzacja/samochody/bmw/seria-5/?search%5Bfilter_enum_car_body%5D%5B0%5D=estate-car&search%5Bfilter_float_price:to%5D=100000&search%5Bfilter_float_year:from%5D=2014&search%5Bfilter_float_enginepower:from%5D=190&search%5Bfilter_enum_condition%5D%5B0%5D=notdamaged",
        "https://www.olx.pl/motoryzacja/samochody/mercedes-benz/klasa-e/?search%5Bfilter_enum_car_body%5D%5B0%5D=estate-car&search%5Bfilter_float_price:to%5D=100000&search%5Bfilter_float_year:from%5D=2014&search%5Bfilter_float_enginepower:from%5D=190&search%5Bfilter_enum_condition%5D%5B0%5D=notdamaged",
        "https://www.olx.pl/motoryzacja/samochody/volvo/v90/?search%5Bfilter_float_price:to%5D=100000&search%5Bfilter_float_year:from%5D=2014&search%5Bfilter_float_enginepower:from%5D=190&search%5Bfilter_enum_condition%5D%5B0%5D=notdamaged",
    ],
}
