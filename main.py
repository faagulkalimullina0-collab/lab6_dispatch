"""Консольное приложение «Диспетчерская отгрузок»."""
import argparse
from models import make_shipment, add_reference, DICTS
from storage import Registry
from search import multi
from sorting import sort_by_keys
from report import table, summary, export_summary

def seed(reg):
    demo = [
        ("2026-10-05", "АИ-92", 2400, "НПЗ Омск", "жд", "доставлено"),
        ("2026-11-02", "ДТ", 5100, "Станция Войновка", "жд", "в пути"),
        ("2026-11-18", "АИ-95", 1800, "НПЗ Омск", "авто", "погрузка"),
        ("2026-11-20", "мазут М-100", 7300, "Порт Приморск", "вода", "план"),
        ("2026-11-25", "СУГ", 900, "ГНС Челябинск", "авто", "план"),
    ]
    for date, product, volume, dest, transport, status in demo:
        reg.add(make_shipment(reg.next_id(), date, product, volume, dest, transport, status))

def ask(prompt):
    return input(prompt).strip()

def cmd_add(reg):
    try:
        rec = make_shipment(reg.next_id(), ask("Дата (ГГГГ-ММ-ДД): "),
            ask(f"Продукт {sorted(DICTS['products'])}: "),
            float(ask("Объём, т: ") or 0), ask("Пункт назначения: "),
            ask(f"Транспорт {sorted(DICTS['transports'])}: "),
            ask(f"Статус {sorted(DICTS['statuses'])}: "))
        reg.add(rec)
        print(f"добавлено id={rec['id']}")
    except (ValueError, KeyError) as exc:
        print(f"ошибка: {exc}")

def cmd_delete(reg):
    try:
        sid = int(ask("ID для удаления: "))
        print("удалено" if reg.delete(sid) else "такого ID нет")
    except ValueError:
        print("ID должен быть целым числом")

def cmd_list_all(reg):
    ids = sort_by_keys(reg, reg.all_ids(), "date")
    print(table(reg, ids) if ids else "реестр пуст")
    print(f"записей: {len(ids)}")

def cmd_add_ref(reg):
    name = ask("Справочник (products/statuses/transports): ")
    if name not in DICTS:
        print("нет такого справочника")
        return
    try:
        print("добавлено" if add_reference(name, ask("Значение: ")) else "уже есть")
    except (ValueError, KeyError) as exc:
        print(f"ошибка: {exc}")

def cmd_remove_ref(reg):
    name = ask("Справочник (products/statuses/transports): ")
    if name not in DICTS:
        print("нет такого справочника")
        return
    ok, reason = reg.remove_reference(name, ask("Значение: "))
    print("удалено" if ok else f"отказ: {reason}")

def cmd_search(reg):
    print("Пустой критерий = не учитывать.")
    product = ask("Продукт: ") or None
    dest = ask("Пункт назначения (подстрока): ") or None
    status = ask("Статус: ") or None
    d_from = ask("Дата с: ") or None
    d_to = ask("Дата по: ") or None
    try:
        lo = ask("Объём от: ")
        hi = ask("Объём до: ")
        ids = multi(reg, product=product, destination=dest, status=status,
            date_from=d_from, date_to=d_to,
            volume_lo=float(lo) if lo else None, volume_hi=float(hi) if hi else None)
        ids = sort_by_keys(reg, ids, "date")
        print(table(reg, ids) if ids else "ничего не найдено")
        print(f"записей: {len(ids)}")
    except ValueError as exc:
        print(f"ошибка: {exc}")

def cmd_sort(reg):
    key = ask("Ключ (id/date/product/volume/destination/transport/status) [date]: ") or "date"
    second = ask("Второй ключ (Enter = нет): ") or None
    direction = ask("Направление (asc/desc) [asc]: ") or "asc"
    try:
        ids = sort_by_keys(reg, reg.all_ids(), key,
                           *([] if second is None else [second]),
                           reverse=(direction == "desc"))
        print(table(reg, ids))
    except ValueError as exc:
        print(exc)

def cmd_summary(reg):
    ids = reg.all_ids()
    if not ids:
        print("реестр пуст")
        return
    data = summary(reg, ids)
    print("Объём по продуктам, т:")
    for product, tons in sorted(data["volume_by_product"].items()):
        print(f" {product:<22} {tons:,.0f}".replace(",", " "))
    print("Объём по статусам, т:")
    for status, tons in sorted(data["volume_by_status"].items()):
        print(f" {status:<12} {tons:,.0f}".replace(",", " "))
    print(f"Уникальных пунктов назначения: {data['unique_destinations']} "
          f"(из {data['shipments']} записей)")

def cmd_edit(reg):
    try:
        sid = int(ask("ID записи: "))
    except ValueError:
        print("ID должен быть целым числом")
        return
    rec = reg.get(sid)
    if rec is None:
        print("запись не найдена")
        return
    try:
        fields = {
            "date": ask(f"Дата [{rec['date']}]: ") or rec["date"],
            "product": ask(f"Продукт [{rec['product']}]: ") or rec["product"],
            "volume": float(ask(f"Объём [{rec['volume']}]: ") or rec["volume"]),
            "destination": ask(f"Пункт назначения [{rec['destination']}]: ") or rec["destination"],
            "transport": ask(f"Транспорт [{rec['transport']}]: ") or rec["transport"],
            "status": ask(f"Статус [{rec['status']}]: ") or rec["status"],
        }
        checked = make_shipment(sid, **fields)
        reg.edit(sid, **{k: v for k, v in checked.items() if k != "id"})
        print("запись обновлена")
    except (ValueError, KeyError) as exc:
        print(f"ошибка: {exc}")

def cmd_export(reg):
    ids = reg.all_ids()
    if not ids:
        print("реестр пуст — экспорт отклонён")
    elif export_summary(reg, ids):
        print("сводка записана в summary.json")
    else:
        print("не удалось записать сводку")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--demo", action="store_true", help="заполнить демо-набор при старте")
    parser.add_argument("--file", default="shipments.json")
    args = parser.parse_args()
    reg = Registry(args.file)
    if args.demo and not reg.records:
        seed(reg)
    menu = {
        "1": ("Добавить отгрузку", cmd_add),
        "2": ("Удалить по ID", cmd_delete),
        "3": ("Реестр (все, сортировка по дате)", cmd_list_all),
        "4": ("Поиск по критериям", cmd_search),
        "5": ("Сортировка", cmd_sort),
        "6": ("Сводка", cmd_summary),
        "7": ("Пополнить справочник", cmd_add_ref),
        "8": ("Удалить значение справочника", cmd_remove_ref),
        "9": ("Редактировать запись", cmd_edit),
        "0": ("Экспорт сводки (summary.json)", cmd_export),
        "q": ("Выход", None),
    }
    while True:
        print()
        for key, (label, _) in menu.items():
            print(f" {key}. {label}")
        choice = input("> ").strip().lower()
        if choice == "q":
            break
        _, fn = menu.get(choice, (None, None))
        if fn is None:
            print("нет такой команды")
        else:
            fn(reg)

if __name__ == "__main__":
    main()
