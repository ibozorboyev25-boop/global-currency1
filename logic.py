"""Hisob-kitob va yordamchi funksiyalar (UI'dan mustaqil)."""
import ast, operator

NAMES = {"USD": "US Dollar", "EUR": "Euro", "RUB": "Russian Ruble", "CNY": "Chinese Yuan",
         "UZS": "Uzbek Som", "GBP": "British Pound", "JPY": "Japanese Yen", "CHF": "Swiss Franc",
         "KZT": "Kazakh Tenge", "TRY": "Turkish Lira", "AED": "UAE Dirham", "KRW": "South Korean Won",
         "INR": "Indian Rupee", "CAD": "Canadian Dollar", "AUD": "Australian Dollar",
         "KGS": "Kyrgyz Som", "TJS": "Tajik Somoni", "SAR": "Saudi Riyal", "PLN": "Polish Zloty",
         "UAH": "Ukrainian Hryvnia", "BRL": "Brazilian Real", "SEK": "Swedish Krona"}
COUNTRY = {"USD": "US", "EUR": "EU", "RUB": "RU", "CNY": "CN", "UZS": "UZ", "GBP": "GB", "JPY": "JP",
           "CHF": "CH", "KZT": "KZ", "TRY": "TR", "AED": "AE", "KRW": "KR", "INR": "IN", "CAD": "CA",
           "AUD": "AU", "KGS": "KG", "TJS": "TJ", "SAR": "SA", "PLN": "PL", "UAH": "UA", "BRL": "BR", "SEK": "SE"}

def fmt(x):
    if x == 0: return "0"
    if abs(x) >= 1000: return f"{x:,.2f}"
    if abs(x) >= 1: return f"{x:,.4f}"
    return f"{x:.6f}"

def parse_amount(text):
    v = float(text.replace(" ", "").replace(",", "."))
    if v < 0 or v != v or v == float("inf"):
        raise ValueError
    return v

def cross(rates, a, b):
    """1 a = ? b (hammasi USD asosidagi kurslardan)."""
    return rates[b] / rates[a]

def convert(amount, a, b, rates, spread_pct):
    """O'rta bozor kursi va bank/shoxobcha kursi (spread = jami farq, %)."""
    mid = cross(rates, a, b)
    h = spread_pct / 200
    buy, sell = mid * (1 - h), mid * (1 + h)   # bank A'ni sotib oladi / sotadi
    return {"mid": mid, "buy": buy, "sell": sell,
            "mid_total": amount * mid, "bank_total": amount * buy}

def stats(points):
    vals = [v for _, v in points]
    return {"min": min(vals), "max": max(vals), "avg": sum(vals) / len(vals),
            "change": (vals[-1] - vals[0]) / vals[0] * 100}

_OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
        ast.Div: operator.truediv, ast.Mod: operator.mod, ast.USub: operator.neg}

def calc_eval(expr):
    """Xavfsiz kalkulyator (eval ishlatilmaydi)."""
    def ev(n):
        if isinstance(n, ast.Expression): return ev(n.body)
        if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)): return n.value
        if isinstance(n, ast.BinOp) and type(n.op) in _OPS: return _OPS[type(n.op)](ev(n.left), ev(n.right))
        if isinstance(n, ast.UnaryOp) and type(n.op) in _OPS: return _OPS[type(n.op)](ev(n.operand))
        raise ValueError
    return ev(ast.parse(expr.replace("×", "*").replace("÷", "/").replace(",", "."), mode="eval"))
