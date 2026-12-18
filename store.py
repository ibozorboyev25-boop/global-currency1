"""Sevimlilar, ogohlantirishlar va sozlamalarni JSON faylda saqlash."""
import json
from pathlib import Path

PATH = Path.home() / ".global_currency.json"
DEFAULT = {"favorites": ["EUR", "RUB", "UZS"], "alerts": [], "spread": 2.0}

def load():
    try:
        d = json.loads(PATH.read_text(encoding="utf-8"))
        return {**DEFAULT, **d}
    except (OSError, ValueError):
        return json.loads(json.dumps(DEFAULT))

def save(data):
    try:
        PATH.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    except OSError:
        pass
