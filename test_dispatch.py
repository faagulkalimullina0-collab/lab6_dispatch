"""11 автономных assert-кейсов. Запуск: python test_dispatch.py."""
import json
import os
import tempfile
from models import make_shipment, add_reference, remove_reference, PRODUCTS
from storage import Registry
from search import multi, by_product, by_status, by_destination
from sorting import sort_by_keys, binary_search
from report import summary, export_summary

with tempfile.TemporaryDirectory() as tmp:
    test_json = os.path.join(tmp, "shipments_test.json")
    reg = Registry(test_json)
    demo = [
        ("2026-10-05", "АИ-92", 2400, "НПЗ Омск", "жд", "доставлено"),
        ("2026-11-02", "ДТ", 5100, "Станция Войновка", "жд", "в пути"),
        ("2026-11-18", "АИ-95", 1800, "НПЗ Омск", "авто", "погрузка"),
        ("2026-11-20", "мазут М-100", 7300, "Порт Приморск", "вода", "план"),
        ("2026-11-25", "СУГ", 900, "ГНС Челябинск", "авто", "план"),
    ]
    for row in demo:
        reg.add(make_shipment(reg.next_id(), *row))

    results = []
    def check(name, fn):
        try:
            fn()
            results.append((name, True, ""))
        except Exception as exc:
            results.append((name, False, f"{type(exc).__name__}: {exc}"))
    def raises(exc, fn):
        try:
            fn()
        except exc:
            return
        raise AssertionError(f"ожидалось исключение {exc.__name__}")

    def t01():
        assert multi(reg) == set()
    def t02():
        assert multi(reg, status="в пути") == by_status(reg, "в пути") == {2}
        assert multi(reg, status="в пути", date_from=None, date_to=None) == {2}
    def t03():
        ids = by_product(reg, "АИ-92")
        ids.add(999)
        assert 999 not in reg.by_product["АИ-92"]
    def t04():
        assert add_reference("products", "Керосин ТС-1") is True
        assert "Керосин ТС-1" in PRODUCTS
        assert add_reference("products", "Керосин ТС-1") is False
        raises(KeyError, lambda: add_reference("unknown", "x"))
    def t05():
        rec = make_shipment(reg.next_id(), "2026-11-30", "Керосин ТС-1", 1200,
                            "НПЗ Омск", "жд", "план")
        assert rec["product"] == "Керосин ТС-1"
        reg.add(rec)
        assert by_product(reg, "Керосин ТС-1") == {6}
    def t06():
        assert by_destination(reg, "Омск") == {1, 3, 6}
        assert by_destination(reg, "Войновка") == {2}
        assert by_destination(reg, "нет") == set()
    def t07():
        assert reg.delete(6) is True
        assert "Керосин ТС-1" not in reg.by_product
        assert by_product(reg, "Керосин ТС-1") == set()
    def t08():
        raises(ValueError, lambda: make_shipment(99, "2026-11-30", "АИ-92", 0,
                                                 "Омск", "жд", "план"))
        raises(ValueError, lambda: make_shipment(99, "2026-11-30", "АИ-92", 100001,
                                                 "Омск", "жд", "план"))
    def t09():
        s = summary(reg, reg.all_ids())
        assert sum(s["volume_by_product"].values()) == sum(s["volume_by_status"].values())
        assert s["unique_destinations"] == 4
        out = os.path.join(tmp, "summary.json")
        assert export_summary(reg, reg.all_ids(), out) is True
        with open(out, encoding="utf-8") as fh:
            assert json.load(fh) == s
        assert export_summary(Registry(os.path.join(tmp, "empty.json")), set(),
                              os.path.join(tmp, "empty_summary.json")) is False
        assert not os.path.exists(os.path.join(tmp, "empty_summary.json"))
    def t10():
        reg.save()
        again = Registry(test_json)
        assert again.records == reg.records
        assert again.by_product == reg.by_product
        assert again.by_status == reg.by_status
    def t11():
        assert reg.edit(5, status="погрузка") is True
        assert 5 not in reg.by_status.get("план", set())
        assert 5 in reg.by_status["погрузка"]
        assert reg.records[5]["status"] == "погрузка"
        ok, reason = reg.remove_reference("products", "Керосин ТС-1")
        assert ok is True and "Керосин ТС-1" not in PRODUCTS
        ids = sort_by_keys(reg, reg.all_ids(), "date")
        assert binary_search(reg, ids, "date", "2026-11-20") == 4
        assert binary_search(reg, ids, "date", "2026-12-31") is None
        raises(ValueError, lambda: sort_by_keys(reg, reg.all_ids(), "product "))

    for name, fn in [
        ("t01_multi_empty", t01), ("t02_multi_one_criterion", t02),
        ("t03_copy_not_link", t03), ("t04_add_reference_twice", t04),
        ("t05_shipment_after_refill", t05), ("t06_destination_substring", t06),
        ("t07_delete_last_id", t07), ("t08_volume_bounds", t08),
        ("t09_summary_full", t09), ("t10_persistence", t10),
        ("t11_new_operations", t11),
    ]:
        check(name, fn)

    for name, ok, reason in results:
        print(f"ok {name}" if ok else f"FAIL {name} — {reason}")
    passed = sum(ok for _, ok, _ in results)
    print(f"пройдено {passed} из {len(results)}")
    if passed != len(results):
        raise SystemExit(1)
