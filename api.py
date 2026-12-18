"""API qatlami: kurslar va tarix. Kalit (API key) kerak emas."""
import json, time, urllib.request, urllib.error
from datetime import date, timedelta

LATEST_URL = "https://open.er-api.com/v6/latest/USD"          # barcha valyutalar, USD asosida
HISTORY_URL = "https://api.frankfurter.dev/v1/{s}..{e}?base={a}&symbols={b}"  # tarix (ECB)
CACHE_SECONDS = 300
_cache = {}

class ApiError(Exception):
    """Foydalanuvchiga ko'rsatiladigan tushunarli xato."""

def _get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "GlobalCurrency/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        if e.code in (404, 422):
            raise ApiError("Bu valyuta juftligi uchun ma'lumot topilmadi.")
        if e.code == 429:
            raise ApiError("So'rovlar juda ko'p. Bir daqiqadan so'ng urinib ko'ring.")
        raise ApiError(f"Server xatosi ({e.code}). Keyinroq urinib ko'ring.")
    except urllib.error.URLError:
        raise ApiError("Internetga ulanib bo'lmadi. Ulanishni tekshiring.")
    except (ValueError, TimeoutError):
        raise ApiError("Serverdan noto'g'ri javob keldi.")

def latest(force=False):
    """{'rates': {kod: USD'ga nisbatan kurs}, 'server_time': str}"""
    hit = _cache.get("latest")
    if hit and not force and time.time() - hit[0] < CACHE_SECONDS:
        return hit[1]
    d = _get(LATEST_URL)
    if d.get("result") != "success" or "rates" not in d:
        raise ApiError("API kurslarni qaytarmadi.")
    out = {"rates": d["rates"], "server_time": d.get("time_last_update_utc", "")}
    _cache["latest"] = (time.time(), out)
    return out

def history(a, b, days):
    """[(sana 'YYYY-MM-DD', kurs), ...]"""
    if a == b:
        raise ApiError("Bir xil valyuta uchun grafik yo'q.")
    key = ("h", a, b, days)
    hit = _cache.get(key)
    if hit and time.time() - hit[0] < 3600:
        return hit[1]
    end = date.today(); start = end - timedelta(days=days)
    try:
        d = _get(HISTORY_URL.format(s=start, e=end, a=a, b=b))
    except ApiError as e:
        raise ApiError(f"{a}/{b} tarixi mavjud emas. Tarix manbasi (ECB) ba'zi valyutalarni (masalan RUB, UZS) qo'llamaydi.") from e
    pts = sorted((day, v[b]) for day, v in d.get("rates", {}).items() if b in v)
    if len(pts) < 2:
        raise ApiError(f"{a}/{b} uchun tarix mavjud emas (ECB bu juftlikni qo'llamaydi).")
    _cache[key] = (time.time(), pts)
    return pts
