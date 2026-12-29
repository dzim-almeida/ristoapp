"""Closed cycles for the CMV report: closings validated one after another, with purchases and use between them.

A closing is a complete count of every countable item (count decision 142), and a cycle goes from one closing
to the next. So N closings make N - 1 closed cycles. This script adds closings until the company has
SEED_CLOSINGS completed ones (default 9, which make 8 closed cycles).

Run it after `seed_count_and_label.py` on the same database: it reuses its accounts, items and lots. Each
closing gets purchases before it (entries, outside the CMV), the kitchen use of each item (the CMV), and
the semi-prepared labels read: whole pots lose a little weight, portions stay. Uses only the public API.
It is safe to run again: it only adds the closings still missing. Local backend only (checked by the seed).

Usage (from the repository root, backend running on localhost:8000):

    SEED_PASSWORD='...' uv run --directory backend python scripts/seed_cmv_cycles.py

Environment:
    SEED_PASSWORD   required (same password as seed_count_and_label.py)
    SEED_CLOSINGS   default 9: completed closings wanted (9 closings = 8 closed cycles)
"""

from __future__ import annotations

import os
import sys
from decimal import Decimal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from seed_count_and_label import (
    DOUGH,
    SAUCE,
    Count,
    admin_token,
    all_pages,
    call,
    new_count,
    password,
    step,
    stock_of,
    unread_labels,
)

TARGET = int(os.environ.get("SEED_CLOSINGS", "9"))
POT_USE = Decimal("0.200")  # kg a whole pot loses between two closings
MIN_POT = Decimal("0.100")

# Bought before each closing (entries: never part of the CMV), in the item's unit
PURCHASES = {  # item: (quantity, unit price in R$)
    "Tomate Italiano": ("12", "8.00"),
    "Queijo Mussarela": ("2", "44.00"),
    "Farinha de Trigo Tipo 00": ("10", "4.50"),
    "Azeite Extra Virgem": ("3", "35.00"),
    "Ovo Branco": ("24", "1.20"),
    "Refrigerante Lata 350 ml": ("12", "3.50"),
}
# Used between two closings, in the item's unit: the CMV of each cycle
USE = {
    "Tomate Italiano": "2",
    "Cebola Branca": "1.5",
    "Alho": "0.2",
    "Manjericão Fresco": "0.1",
    "Farinha de Trigo Tipo 00": "3",
    "Azeite Extra Virgem": "0.8",
    "Sal Refinado": "0.2",
    "Pimenta Calabresa Moída": "0.05",
    "Queijo Mussarela": "0.8",
    "Ovo Branco": "10",
    "Refrigerante Lata 350 ml": "6",
    "Corante Descontinuado": "0.1",
}
# Causes written with some closings (a cause explains part of the difference, the rest is the CMV)
CAUSES = ("waste", "unlogged_consumption", "breakage")
CAUSED_ITEMS = ("Tomate Italiano", "Alho", "Queijo Mussarela")


def completed_closings(token: str) -> list[dict]:
    return [
        row
        for row in all_pages(token, "/stock-count/executions")
        if row["kind"] == "closing" and row["status"] == "completed"
    ]


def stored_labels(token: str) -> dict[str, list[dict]]:
    """The labels still in stock, per semi-prepared item (read again in every closing)."""
    result: dict[str, list[dict]] = {SAUCE["name"]: [], DOUGH["name"]: []}
    for lot in all_pages(token, "/inventory/lots"):
        name = lot.get("item", {}).get("name") or lot.get("item_name")
        if name not in result:
            continue
        status, payload = call("GET", f"/inventory/lots/{lot['id']}/labels", token)
        if status < 300:
            result[name] += [
                label
                for label in payload["data"]["labels"]
                if label["status"] == "stored"
            ]
    return result


def validate(token: str, count: Count, causes: list[dict]) -> bool:
    """Validate and write off. The labels not read are classified as "Saída sem leitura" (none here, by design)."""
    body = {
        "purchases_attested": True,
        "causes": causes,
        "unread_labels": unread_labels(token, count.id),
    }
    status, payload = call(
        "POST", f"/stock-count/executions/{count.id}/validate", token, body
    )
    return step(f"{count.code}: validar e baixar", status, payload) is not None


def purchases(token: str, items: dict[str, dict]) -> None:
    for name, (quantity, price) in PURCHASES.items():
        if name in items:
            step(
                f"compra: {name} ({quantity} {items[name]['unit']})",
                *call(
                    "POST",
                    "/inventory/movements",
                    token,
                    {
                        "movement_type": "purchase",
                        "item_id": items[name]["id"],
                        "quantity": quantity,
                        "unit": items[name]["unit"],
                        "cost": {"unit_price": price},
                        "reason": "Compra de teste (seed CMV)",
                    },
                ),
            )


def close_cycle(token: str, number: int, items: dict[str, dict]) -> bool:
    """One closing: purchases, a complete blind count, submit and validate."""
    purchases(token, items)
    stock = stock_of(token)
    count = new_count(
        token,
        {"scope": "all", "modality": "blind", "start": True},
        f"fechamento {number}",
    )
    if not count:
        return False
    rows = count.items()
    for name, row in rows.items():
        if row["item"]["kind"] == "semi_prepared":
            continue
        left = max(
            stock.get(name, Decimal(0)) - Decimal(USE.get(name, "0")), Decimal(0)
        )
        count.measure_unit(
            name, left, row["item"]["unit"], f"{name}: uso de {USE.get(name, '0')}"
        )

    for label in (lab for labels in stored_labels(token).values() for lab in labels):
        if label["label"] == "Lote inteiro":
            weight = max(Decimal(label["quantity"]) - POT_USE, MIN_POT)
            count.read_label(label["label_code"], f"{weight:.3f}")
        else:
            count.read_label(label["label_code"])

    if not count.submit():
        return False
    causes = []
    if (
        number % 2 == 0
    ):  # every other closing, one item carries an explained part of its difference
        name = CAUSED_ITEMS[number % len(CAUSED_ITEMS)]
        if name in rows:
            causes.append(
                {"item_id": rows[name]["id"], "cause": CAUSES[number % len(CAUSES)]}
            )
    return validate(token, count, causes)


def main() -> None:
    token = admin_token(password())
    items = {
        row["name"]: row for row in all_pages(token, "/inventory/items?status=all")
    }
    if SAUCE["name"] not in items or DOUGH["name"] not in items:
        sys.exit(
            "Rode antes scripts/seed_count_and_label.py neste banco: faltam os semi-preparados."
        )

    # A closing left awaiting validation (from an earlier run of the base seed) is finished first
    for row in all_pages(token, "/stock-count/executions"):
        if row["kind"] == "closing" and row["status"] == "awaiting_validation":
            print(f"Finalizando {row['code']} (fechamento pendente):")
            validate(token, Count(token, row), [])

    closed = completed_closings(token)
    print(f"Fechamentos concluídos: {len(closed)} (meta {TARGET})")
    for number in range(len(closed) + 1, TARGET + 1):
        print(f"Fechamento {number}:")
        if not close_cycle(token, number, items):
            print(f"  parou no fechamento {number}: veja o erro acima")
            break

    closed = completed_closings(token)
    print("\n" + "=" * 78)
    print(
        f"Fechamentos concluídos: {len(closed)} -> ciclos fechados: {max(len(closed) - 1, 0)}"
    )
    for row in sorted(closed, key=lambda r: r["code"]):
        print(f"  {row['code']}  validado em {row['validated_at']}")
    print("Abra Estoque > Contagens > Relatório/CMV para ver os ciclos.")


if __name__ == "__main__":
    main()
