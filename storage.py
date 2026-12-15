"""Реестр отгрузок и индексы значение -> множество идентификаторов."""
import json
import os
from models import DICTS, remove_reference

class Registry:
    def __init__(self, path="shipments.json"):
        self.path = path
        self.records = {}
        self.by_product = {}
        self.by_destination = {}
        self.by_status = {}
        self.load()

    def _index_add(self, rec):
        for index, field in (
            (self.by_product, "product"),
            (self.by_destination, "destination"),
            (self.by_status, "status"),
        ):
            index.setdefault(rec[field], set()).add(rec["id"])

    def _index_remove(self, rec):
        for index, field in (
            (self.by_product, "product"),
            (self.by_destination, "destination"),
            (self.by_status, "status"),
        ):
            ids = index.get(rec[field])
            if ids is not None:
                ids.discard(rec["id"])
                if not ids:
                    del index[rec[field]]

    def _rebuild_indexes(self):
        self.by_product.clear()
        self.by_destination.clear()
        self.by_status.clear()
        for rec in self.records.values():
            self._index_add(rec)

    def load(self):
        if not os.path.exists(self.path):
            return
        with open(self.path, encoding="utf-8") as fh:
            raw = json.load(fh)
        self.records = {int(k): v for k, v in raw.items()}
        self._rebuild_indexes()

    def save(self):
        with open(self.path, "w", encoding="utf-8") as fh:
            json.dump(self.records, fh, ensure_ascii=False, indent=2)

    def next_id(self):
        return max(self.records, default=0) + 1

    def add(self, rec):
        sid = int(rec["id"])
        if sid in self.records:
            raise ValueError(f"запись с ID {sid} уже существует")
        self.records[sid] = rec
        self._index_add(rec)
        self.save()

    def delete(self, shipment_id):
        rec = self.records.pop(int(shipment_id), None)
        if rec is None:
            return False
        self._index_remove(rec)
        self.save()
        return True

    def get(self, shipment_id):
        return self.records.get(int(shipment_id))

    def all_ids(self):
        return set(self.records)

    def edit(self, shipment_id, **fields):
        rec = self.records.get(int(shipment_id))
        if rec is None or not fields:
            return rec is not None
        allowed = {"date", "product", "volume", "destination", "transport", "status"}
        if set(fields) - allowed:
            raise ValueError("нельзя изменять неизвестные поля или id")
        updated = dict(rec)
        updated.update(fields)
        self._index_remove(rec)
        rec.update(updated)
        self._index_add(rec)
        self.save()
        return True

    def remove_reference(self, name, value):
        if name not in DICTS:
            raise KeyError(f"нет такого справочника: {name!r}")
        used = []
        if name == "products":
            ids = self.by_product.get(value, set())
            if ids:
                used.append(f"by_product: {len(ids)} записей")
        elif name == "statuses":
            ids = self.by_status.get(value, set())
            if ids:
                used.append(f"by_status: {len(ids)} записей")
        elif name == "transports":
            count = sum(1 for r in self.records.values() if r["transport"] == value)
            if count:
                used.append(f"records: {count} записей (индекса нет)")
        if used:
            return False, "значение используется — " + "; ".join(used)
        ok = remove_reference(name, value)
        return ok, "" if ok else "значения нет в справочнике"
