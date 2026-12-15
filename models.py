"""Записи отгрузок и справочники, хранящиеся в dicts.json."""
import json
import os

FIELDS = ("id", "date", "product", "volume", "destination", "transport", "status")
DICT_PATH = "dicts.json"
_DEFAULTS = {
    "products": ["АИ-92", "АИ-95", "АИ-100", "ДТ", "мазут М-100",
                 "бензин-растворитель", "СУГ"],
    "statuses": ["план", "погрузка", "в пути", "доставлено", "отменено"],
    "transports": ["жд", "авто", "труба", "вода"],
}

def _load_dicts():
    if not os.path.exists(DICT_PATH):
        return {k: set(v) for k, v in _DEFAULTS.items()}
    with open(DICT_PATH, encoding="utf-8") as fh:
        raw = json.load(fh)
    return {k: set(v) for k, v in raw.items()}

DICTS = _load_dicts()
PRODUCTS = DICTS["products"]
STATUSES = DICTS["statuses"]
TRANSPORT = DICTS["transports"]

def _save_dicts():
    with open(DICT_PATH, "w", encoding="utf-8") as fh:
        json.dump({k: sorted(v) for k, v in DICTS.items()},
                  fh, ensure_ascii=False, indent=2)

def add_reference(name, value):
    if name not in DICTS:
        raise KeyError(f"нет такого справочника: {name!r}")
    value = value.strip()
    if not value:
        raise ValueError("значение справочника не должно быть пустым")
    if value in DICTS[name]:
        return False
    DICTS[name].add(value)
    _save_dicts()
    return True

def remove_reference(name, value):
    if name not in DICTS:
        raise KeyError(f"нет такого справочника: {name!r}")
    if value not in DICTS[name]:
        return False
    DICTS[name].remove(value)
    _save_dicts()
    return True

def make_shipment(shipment_id, date, product, volume, destination, transport, status):
    if product not in PRODUCTS:
        raise ValueError(f"нефтепродукт не из справочника: {product!r}")
    if status not in STATUSES:
        raise ValueError(f"статус не из справочника: {status!r}")
    if transport not in TRANSPORT:
        raise ValueError(f"транспорт не из справочника: {transport!r}")
    try:
        volume = float(volume)
    except (TypeError, ValueError):
        raise ValueError("объём должен быть числом")
    if not (0 < volume <= 100_000):
        raise ValueError(f"объём вне диапазона (0; 100000]: {volume}")
    date = str(date).strip()
    # ISO-формат YYYY-MM-DD обеспечивает корректную сортировку строк.
    import datetime
    try:
        datetime.date.fromisoformat(date)
    except ValueError:
        raise ValueError("дата должна иметь формат ГГГГ-ММ-ДД")
    destination = str(destination).strip()
    if not destination:
        raise ValueError("пункт назначения не должен быть пустым")
    return {
        "id": int(shipment_id), "date": date, "product": product,
        "volume": volume, "destination": destination,
        "transport": transport, "status": status,
    }
