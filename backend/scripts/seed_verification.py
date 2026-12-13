"""Dados fictícios para verificar e corrigir as telas no localhost (ver .agent/docs/_shared/dados-de-verificacao.md).

Usa só a API pública: não toca no banco diretamente. Cria o que faltar; o que já existe é ignorado.

Uso (a partir da raiz do repositório, com o backend no ar):

    SEED_EMAIL=conta@example.com SEED_PASSWORD=... uv run --directory backend python scripts/seed_verification.py

A conta precisa ser admin da empresa. Nenhuma senha fica neste arquivo.
"""

from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request

BASE = os.environ.get("SEED_API", "http://localhost:8000/api/v1")
ORIGIN = "http://localhost:5173"


def call(method: str, path: str, token: str | None = None, body: dict | None = None) -> tuple[int, dict]:
    data = json.dumps(body).encode("utf-8") if body is not None else None
    request = urllib.request.Request(BASE + path, data=data, method=method)
    request.add_header("Content-Type", "application/json")
    request.add_header("Origin", ORIGIN)
    if token:
        request.add_header("Authorization", f"Bearer {token}")
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            return response.status, json.loads(response.read() or b"{}")
    except urllib.error.HTTPError as error:
        return error.code, json.loads(error.read() or b"{}")


def step(label: str, status: int, payload: dict) -> dict | None:
    """Prints the outcome; returns the data when the call created or read something."""
    if status < 300:
        print(f"  ok   {label}")
        return payload.get("data")
    error = payload.get("error", {})
    details = "; ".join(f"{d.get('field')}: {d.get('message')}" for d in error.get("details", []))
    print(f"  skip {label} ({status}: {error.get('message', '')} {details})")
    return None


def options(token: str, path: str) -> list[dict]:
    status, payload = call("GET", path, token)
    return payload.get("data", []) if status < 300 else []


def login() -> str:
    email = os.environ.get("SEED_EMAIL")
    password = os.environ.get("SEED_PASSWORD")
    if not email or not password:
        sys.exit("Defina SEED_EMAIL e SEED_PASSWORD (conta admin do ambiente local).")
    status, payload = call("POST", "/auth/login", body={"email": email, "password": password})
    if status >= 300:
        sys.exit(f"Login falhou ({status}). Confira a conta e a API em {BASE}.")
    return payload["data"]["access_token"]


def find_id(rows: list[dict], name: str) -> str | None:
    return next((row["id"] for row in rows if row.get("name") == name), None)


# Insumos: nome, categoria, unidade, mínimo, máximo, estoque inicial, preço unitário.
# Um deles fica abaixo do mínimo, para o card "Abaixo do mínimo" e o filtro de nível.
ITEMS = [
    ("Queijo Mussarela Teste", "Laticinios Teste", "kg", "2", "10", "5", "42.90"),
    ("Farinha de Trigo Tipo 00 Teste", "Secos Teste", "kg", "5", "40", "22", "6.40"),
    ("Tomate Italiano Pelado Teste", "Hortifruti Teste", "kg", "3", "15", "1", "11.20"),
    ("Manjericao Fresco Teste", "Hortifruti Teste", "kg", "0.5", "2", "1.2", "38.00"),
    ("Azeite Extra Virgem Teste", "Secos Teste", "l", "2", "12", "8", "34.50"),
]

# Fichas: sub-receita e prato final que usam os insumos acima.
SUB_RECIPE = {
    "name": "Molho de Tomate Teste",
    "category": "Molhos Teste",
    "control_unit": "kg",
    "yield_quantity": "3",
    "portions": 6,
    "prep_time_minutes": 35,
    "description": "Molho base da casa (dado de teste).",
    "steps": ["Refogar o alho no azeite.", "Adicionar o tomate e cozinhar por 25 minutos."],
    "items": [
        {"item": "Tomate Italiano Pelado Teste", "unit": "kg", "gross": "2.5", "net": "2.2", "factor": "1.14"},
        {"item": "Azeite Extra Virgem Teste", "unit": "l", "gross": "0.1"},
    ],
    "min_stock": "1",
    "max_stock": "9",
    "initial_stock": "2",
}

FINAL_DISH = {
    "name": "Pizza Margherita Teste",
    "category": "Pratos Teste",
    "portions": 1,
    "prep_time_minutes": 20,
    "markup": "3.50",
    "menu_price": "45.00",
    "items": [
        {"item": "Farinha de Trigo Tipo 00 Teste", "unit": "kg", "gross": "0.25"},
        {"item": "Queijo Mussarela Teste", "unit": "kg", "gross": "0.15"},
        {"item": "Manjericao Fresco Teste", "unit": "kg", "gross": "0.01"},
    ],
}


def main() -> None:
    token = login()
    print("Conta admin autenticada.")

    print("Modos de conservação (sugeridos):")
    step("modos sugeridos", *call("POST", "/inventory/conservation-modes/suggested", token))
    modes = options(token, "/inventory/conservation-modes/options")
    mode_id = modes[0]["id"] if modes else None

    print("Categorias de insumo:")
    for name in sorted({item[1] for item in ITEMS}):
        step(f"categoria {name}", *call("POST", "/inventory/categories", token, {"name": name}))
    categories = options(token, "/inventory/categories/options")
    # Every item needs a group (Inventory 47): one "Geral" group with the categories linked
    step("grupo Geral", *call("POST", "/inventory/groups", token, {"name": "Geral"}))
    group_id = find_id(options(token, "/inventory/groups/options"), "Geral")
    for name in sorted({item[1] for item in ITEMS}):
        step(
            f"vínculo {name}",
            *call("POST", f"/inventory/groups/{group_id}/categories", token, {"category_id": find_id(categories, name)}),
        )

    print("Insumos:")
    for name, category, unit, minimum, maximum, stock, price in ITEMS:
        body = {
            "name": name,
            "group_id": group_id,
            "category_id": find_id(categories, category),
            "unit": unit,
            "min_stock": minimum,
            "max_stock": maximum,
            "packages": [],
            "initial_stock": {"quantity": stock, "unit": unit},
            "initial_cost": {"unit_price": price},
        }
        step(f"insumo {name}", *call("POST", "/inventory/items", token, body))

    print("Categorias de ficha:")
    step("categorias de ficha sugeridas", *call("POST", "/recipes/categories/suggested", token))
    for name in (SUB_RECIPE["category"], FINAL_DISH["category"]):
        step(f"categoria de ficha {name}", *call("POST", "/recipes/categories", token, {"name": name}))
    recipe_categories = options(token, "/recipes/categories/options")

    status, payload = call("GET", "/inventory/items?page=1&page_size=100", token)
    item_ids = {row["name"]: row["id"] for row in payload.get("data", [])} if status < 300 else {}

    def lines(spec: list[dict]) -> list[dict]:
        built = []
        for line in spec:
            row = {
                "inventory_item_id": item_ids.get(line["item"]),
                "unit": line["unit"],
                "gross_quantity": line["gross"],
            }
            # Each line takes a correction factor or a net quantity, never both (the gross one by default)
            if "factor" in line:
                row["correction_factor"] = line["factor"]
            else:
                row["net_quantity"] = line.get("net", line["gross"])
            built.append(row)
        return built

    print("Fichas técnicas:")
    sub_body = {
        "recipe_type": "sub_recipe",
        "name": SUB_RECIPE["name"],
        "category_id": find_id(recipe_categories, SUB_RECIPE["category"]),
        "control_unit": SUB_RECIPE["control_unit"],
        "yield_quantity": SUB_RECIPE["yield_quantity"],
        "portions": SUB_RECIPE["portions"],
        "prep_time_minutes": SUB_RECIPE["prep_time_minutes"],
        "description": SUB_RECIPE["description"],
        "steps": SUB_RECIPE["steps"],
        "items": lines(SUB_RECIPE["items"]),
        "labor_cost": "8.00",
        "losses_cost": "0.00",
        "min_stock": SUB_RECIPE["min_stock"],
        "max_stock": SUB_RECIPE["max_stock"],
        "initial_stock": SUB_RECIPE["initial_stock"],
        "shelf_lives": [{"conservation_mode_id": mode_id, "value": 3, "unit": "days"}] if mode_id else None,
    }
    step("sub-receita Molho de Tomate Teste", *call("POST", "/recipes/recipes", token, sub_body))

    dish_body = {
        "recipe_type": "final_dish",
        "name": FINAL_DISH["name"],
        "category_id": find_id(recipe_categories, FINAL_DISH["category"]),
        "portions": FINAL_DISH["portions"],
        "prep_time_minutes": FINAL_DISH["prep_time_minutes"],
        "items": lines(FINAL_DISH["items"]),
        "steps": ["Abrir a massa, cobrir com molho e queijo, assar."],
        "labor_cost": "4.00",
        "additional_costs": "0.00",
        "other_fees": "0.00",
        "markup": FINAL_DISH["markup"],
        "menu_price": FINAL_DISH["menu_price"],
    }
    step("prato Pizza Margherita Teste", *call("POST", "/recipes/recipes", token, dish_body))

    print("Movimentações:")
    tomato = item_ids.get("Tomate Italiano Pelado Teste")
    status, movements = call("GET", "/inventory/movements?page=1&page_size=100", token)
    already = "Validade vencida (teste)" in json.dumps(movements) if status < 300 else False
    if tomato and not already:
        step(
            "perda de tomate (validade)",
            *call(
                "POST",
                "/inventory/movements",
                token,
                {"movement_type": "waste", "item_id": tomato, "quantity": "0.5", "unit": "kg", "reason": "Validade vencida (teste)"},
            ),
        )

    print("Produção:")
    status, recipes = call("GET", "/recipes/recipes?page=1&page_size=100", token)
    sub_id = next((row["id"] for row in recipes.get("data", []) if row.get("name") == SUB_RECIPE["name"]), None) if status < 300 else None
    if sub_id:
        # Free stock for the order (the waste above took some): one purchase, marked by its reason
        status, movements = call("GET", "/inventory/movements?page=1&page_size=100", token)
        bought = "Compra de teste (seed)" in json.dumps(movements) if status < 300 else False
        if tomato and not bought:
            step(
                "compra de tomate para a produção",
                *call(
                    "POST",
                    "/inventory/movements",
                    token,
                    {
                        "movement_type": "purchase",
                        "item_id": tomato,
                        "quantity": "5",
                        "unit": "kg",
                        "cost": {"unit_price": "11.20"},
                        "reason": "Compra de teste (seed)",
                    },
                ),
            )
        order_body = {"lines": [{"recipe_id": sub_id, "quantity": "1"}]}
        status, existing = call("GET", "/production/orders?page=1&page_size=100", token)
        has_order = any(row.get("recipe", {}).get("id") == sub_id for row in existing.get("data", [])) if status < 300 else False
        pending = [row["id"] for row in existing.get("data", []) if row.get("recipe", {}).get("id") == sub_id and row.get("status") == "pending"] if status < 300 else []
        if has_order:
            print("  skip ordem de produção do Molho de Tomate (já existe)")
            for order_id in pending:
                step(
                    "conclusão da ordem pendente (lote com validade)",
                    *call("POST", f"/production/orders/{order_id}/completion", token, {"actual_quantity": "1"}),
                )
        elif step("previa da ordem", *call("POST", "/production/orders/preview", token, order_body)) is not None:
            created = step("ordem de produção do Molho de Tomate", *call("POST", "/production/orders", token, order_body))
            # Completing it gives a lot, its validity and labels (the tests of ENH-008 and ISSUE-009)
            if created:
                order_id = created[0]["id"]
                step(
                    "conclusão da ordem (lote com validade)",
                    *call("POST", f"/production/orders/{order_id}/completion", token, {"actual_quantity": "1"}),
                )

    print("Concluído. Confira as telas no localhost; os dados ficam no banco local.")


if __name__ == "__main__":
    main()
