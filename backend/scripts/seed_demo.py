"""Demo catalog to test the whole system by hand: 20 items, 3 suppliers with prices and 8 recipes.

It only fills the catalog and the initial stock, so purchases, counts, productions and sales can be done
on the screens. Uses only the public API (no database access) and the standard library. It is safe to run
again: whatever already exists, by name, is skipped.

It may target a remote API. A remote target must be https and asks for the company
name before writing. Use a company created only for tests: the API has no bulk undo.

Usage (Python 3.11+, from the repository root; the password is prompted without echo):

    python backend/scripts/seed_demo.py --api https://<backend>/api/v1 --email admin@example.com

Environment:
    SEED_PASSWORD  optional: the admin password, instead of the prompt
"""

from __future__ import annotations

import argparse
import getpass
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

LOCAL_HOSTS = ("localhost", "127.0.0.1", "::1")
TIMEOUT_SECONDS = 90  # a sleeping server takes about a minute to answer the first request

# group: categories (a count can be split by group)
GROUPS = {
    "Perecíveis": ["Hortifruti", "Carnes e Aves", "Laticínios e Ovos"],
    "Estoque Seco": ["Mercearia"],
    "Bebidas": ["Bebidas"],
}

PRODUCE, MEAT, WHOLESALE = "Hortifruti Boa Safra", "Frigorífico Serrana", "Atacado Central"
SUPPLIERS = [
    (PRODUCE, "Entrega às segundas, quartas e sextas.", "Marina Souza", "11900000001"),
    (MEAT, "Carnes, aves e frios. Pedido até as 16h.", "Rogério Lima", "11900000002"),
    (WHOLESALE, "Mercearia, laticínios e bebidas.", "Patrícia Nunes", "11900000003"),
]

# name, category, unit, min, max, initial stock, unit price, package (name, factor), {supplier: price}
# Bacon, Parmesão and Água start below the minimum. Some items have two suppliers, to compare prices.
ITEMS = [
    ("Tomate Italiano", "Hortifruti", "kg", "8", "50", "30", "8.90", ("Caixa 20 kg", "20"), {PRODUCE: "8.90", WHOLESALE: "9.80"}),
    ("Cebola", "Hortifruti", "kg", "5", "30", "15", "4.50", ("Saco 20 kg", "20"), {PRODUCE: "4.50"}),
    ("Alho", "Hortifruti", "kg", "1", "6", "3", "28.00", None, {PRODUCE: "28.00", WHOLESALE: "26.50"}),
    ("Manjericão Fresco", "Hortifruti", "kg", "0.3", "2", "1", "38.00", None, {PRODUCE: "38.00"}),
    ("Batata Inglesa", "Hortifruti", "kg", "10", "60", "25", "5.20", ("Saco 25 kg", "25"), {PRODUCE: "5.20"}),
    ("Carne Moída", "Carnes e Aves", "kg", "5", "30", "14", "34.90", None, {MEAT: "34.90"}),
    ("Peito de Frango", "Carnes e Aves", "kg", "8", "40", "20", "19.90", ("Caixa 10 kg", "10"), {MEAT: "19.90"}),
    ("Bacon", "Carnes e Aves", "kg", "3", "12", "1.5", "36.00", None, {MEAT: "36.00", WHOLESALE: "38.50"}),
    ("Queijo Mussarela", "Laticínios e Ovos", "kg", "6", "30", "16", "42.00", ("Peça 4 kg", "4"), {MEAT: "42.00", WHOLESALE: "40.50"}),
    ("Queijo Parmesão", "Laticínios e Ovos", "kg", "2", "8", "1", "78.00", None, {MEAT: "78.00"}),
    ("Creme de Leite", "Laticínios e Ovos", "l", "4", "24", "12", "18.00", ("Caixa 12 L", "12"), {WHOLESALE: "18.00"}),
    ("Manteiga", "Laticínios e Ovos", "kg", "2", "10", "5", "44.00", None, {WHOLESALE: "44.00"}),
    ("Ovo", "Laticínios e Ovos", "un", "60", "360", "180", "0.80", ("Cartela 30 un", "30"), {WHOLESALE: "0.80", PRODUCE: "0.90"}),
    ("Farinha de Trigo", "Mercearia", "kg", "20", "150", "75", "5.50", ("Saco 25 kg", "25"), {WHOLESALE: "5.50"}),
    ("Arroz Branco", "Mercearia", "kg", "10", "60", "30", "6.20", ("Pacote 5 kg", "5"), {WHOLESALE: "6.20"}),
    ("Espaguete", "Mercearia", "kg", "5", "40", "20", "9.50", ("Pacote 500 g", "0.5"), {WHOLESALE: "9.50"}),
    ("Azeite Extra Virgem", "Mercearia", "l", "3", "20", "10", "46.00", ("Lata 5 L", "5"), {WHOLESALE: "46.00"}),
    ("Sal Refinado", "Mercearia", "kg", "2", "15", "8", "2.40", None, {WHOLESALE: "2.40"}),
    ("Refrigerante Lata 350 ml", "Bebidas", "un", "24", "240", "96", "3.10", ("Fardo 12 un", "12"), {WHOLESALE: "3.10"}),
    ("Água Mineral 500 ml", "Bebidas", "un", "24", "240", "12", "1.40", ("Fardo 12 un", "12"), {WHOLESALE: "1.40"}),
]
RESALE_CATEGORY = "Bebidas"  # sold as they come, without a recipe

# name, category, yield (kg), portions, minutes, labor cost, min, max, shelf life (days), steps, lines
# A line is (item, gross) or (item, gross, net), in the unit of the item
SUB_RECIPES = [
    ("Molho de Tomate", "Molhos", "4", 20, 50, "8.00", "2", "16", 4,
     ["Refogar a cebola e o alho no azeite.", "Juntar o tomate e cozinhar por 40 minutos.", "Acertar o sal e finalizar com manjericão."],
     [("Tomate Italiano", "5", "4.5"), ("Cebola", "0.6", "0.5"), ("Alho", "0.06", "0.05"), ("Azeite Extra Virgem", "0.15"),
      ("Manjericão Fresco", "0.05"), ("Sal Refinado", "0.04")]),
    ("Massa de Pizza", "Massas", "8", 32, 90, "12.00", "4", "24", 3,
     ["Misturar a farinha, o sal, o azeite e a água.", "Sovar por 15 minutos.", "Descansar por 1 hora e porcionar."],
     [("Farinha de Trigo", "5"), ("Azeite Extra Virgem", "0.25"), ("Sal Refinado", "0.1")]),
    ("Molho Branco", "Molhos", "3", 15, 25, "6.00", "1", "9", 3,
     ["Derreter a manteiga e juntar a farinha.", "Acrescentar o creme de leite aos poucos.", "Cozinhar até engrossar e acertar o sal."],
     [("Creme de Leite", "2.5"), ("Manteiga", "0.25"), ("Farinha de Trigo", "0.25"), ("Sal Refinado", "0.02")]),
]

# name, category, minutes, labor cost, markup, menu price, steps, lines
DISHES = [
    ("Pizza Margherita", "Pizzas", 20, "4.00", "3.50", "49.00",
     ["Abrir a massa.", "Cobrir com molho e mussarela.", "Assar e finalizar com manjericão."],
     [("Massa de Pizza", "0.3"), ("Molho de Tomate", "0.1"), ("Queijo Mussarela", "0.18"), ("Manjericão Fresco", "0.005")]),
    ("Pizza de Frango com Bacon", "Pizzas", 25, "4.50", "3.50", "58.00",
     ["Abrir a massa.", "Cobrir com molho, frango, bacon e mussarela.", "Assar até dourar."],
     [("Massa de Pizza", "0.3"), ("Molho de Tomate", "0.1"), ("Peito de Frango", "0.15", "0.14"), ("Bacon", "0.04"),
      ("Queijo Mussarela", "0.14")]),
    ("Espaguete à Bolonhesa", "Pratos", 20, "4.00", "3.20", "42.00",
     ["Dourar a carne.", "Juntar o molho e cozinhar por 10 minutos.", "Servir sobre a massa com parmesão."],
     [("Espaguete", "0.12"), ("Carne Moída", "0.12"), ("Molho de Tomate", "0.15"), ("Queijo Parmesão", "0.015")]),
    ("Espaguete ao Molho Branco com Bacon", "Pratos", 20, "4.00", "3.20", "44.00",
     ["Dourar o bacon.", "Aquecer o molho branco e juntar o bacon.", "Misturar a massa e finalizar com parmesão."],
     [("Espaguete", "0.12"), ("Molho Branco", "0.15"), ("Bacon", "0.05"), ("Queijo Parmesão", "0.015")]),
    ("Frango Grelhado com Arroz e Batata", "Pratos", 30, "5.00", "3.20", "39.00",
     ["Temperar e grelhar o frango na manteiga.", "Cozinhar o arroz.", "Assar a batata e montar o prato."],
     [("Peito de Frango", "0.2", "0.18"), ("Arroz Branco", "0.08"), ("Batata Inglesa", "0.2", "0.17"), ("Manteiga", "0.015"),
      ("Sal Refinado", "0.004")]),
]


class Api:
    def __init__(self, base: str) -> None:
        self.base = base.rstrip("/")
        self.token: str | None = None
        self.failures = 0

    def call(self, method: str, path: str, body: dict | None = None) -> tuple[int, dict]:
        data = json.dumps(body).encode("utf-8") if body is not None else None
        request = urllib.request.Request(self.base + path, data=data, method=method)
        request.add_header("Content-Type", "application/json")
        request.add_header("User-Agent", "ristoapp-seed")
        if self.token:
            request.add_header("Authorization", f"Bearer {self.token}")
        try:
            with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
                return response.status, _json(response.read())
        except urllib.error.HTTPError as error:
            return error.code, _json(error.read())
        except OSError as error:  # URLError and timeouts included
            sys.exit(f"Sem resposta de {self.base} ({error}). Confira o endereço e rode de novo: o que já existe é pulado.")

    def rows(self, path: str) -> list[dict]:
        """Every page of a list; stops the seed on an error, or existing data would be created twice."""
        rows: list[dict] = []
        page = 1
        while True:
            joiner = "&" if "?" in path else "?"
            status, payload = self.call("GET", f"{path}{joiner}page={page}&page_size=100")
            if status >= 300:
                sys.exit(f"Não foi possível ler {path} ({status}: {_describe(payload)}).")
            rows += payload["data"]
            if len(payload["data"]) < 100:
                return rows
            page += 1

    def ids(self, path: str) -> dict[str, str]:
        return {row["name"]: row["id"] for row in self.rows(path)}

    def create(self, label: str, path: str, body: dict | None = None) -> dict | None:
        """POST and print the outcome. A conflict means it is already there."""
        status, payload = self.call("POST", path, body)
        if status < 300:
            print(f"  ok    {label}")
            return payload.get("data")
        if status == 409:
            print(f"  pulou {label} ({_describe(payload)})")
            return None
        self.failures += 1
        print(f"  ERRO  {label} ({status}: {_describe(payload)})")
        return None


def _json(raw: bytes) -> dict:
    try:
        payload = json.loads(raw) if raw else {}
    except ValueError:
        payload = None
    return payload if isinstance(payload, dict) else {"error": {"message": raw.decode("utf-8", "replace")[:200]}}


def _describe(payload: dict) -> str:
    error = payload.get("error") or {}
    details = "; ".join(f"{d.get('field')}: {d.get('message')}" for d in error.get("details") or [])
    return f"{error.get('message', 'sem detalhes')} {details}".strip()


def login(api: Api, email: str, password: str) -> dict:
    """Authenticate as an admin; return the company of the session."""
    status, payload = api.call("POST", "/auth/login", {"email": email, "password": password})
    if status >= 300:
        sys.exit(f"Login recusado ({status}: {_describe(payload)}).")
    session = payload.get("data") or {}
    if "access_token" not in session:
        sys.exit("Esta conta ainda tem senha provisória. Entre pelo aplicativo, troque a senha e rode de novo.")
    if session["company"]["role"] != "admin":
        sys.exit("A conta precisa ser admin da empresa.")
    api.token = session["access_token"]
    return session["company"]


def confirm_remote(api: Api, company: dict) -> None:
    """The person types the company name: demo data must not land in a real restaurant."""
    ours = {item[0] for item in ITEMS} | {recipe[0] for recipe in SUB_RECIPES}
    others = [name for name in api.ids("/inventory/items?status=all") if name not in ours]
    print(f"\nDestino: {api.base}\nEmpresa: {company['trade_name']}")
    if others:
        print(f"ATENÇÃO: esta empresa já tem {len(others)} insumos que não são desta seed. Ela é mesmo de teste?")
    print("Os dados são fictícios e não há como desfazer em massa.")
    if input("Digite o nome da empresa para continuar: ").strip() != company["trade_name"]:
        sys.exit("Nome diferente. Nada foi criado.")


def seed_groups(api: Api) -> tuple[dict[str, str], dict[str, str]]:
    print("\nGrupos e categorias de insumo:")
    groups, categories = api.ids("/inventory/groups"), api.ids("/inventory/categories")
    for group, names in GROUPS.items():
        if group not in groups:
            api.create(f"grupo {group}", "/inventory/groups", {"name": group})
        for name in names:
            if name not in categories:
                api.create(f"categoria {name}", "/inventory/categories", {"name": name})
    groups, categories = api.ids("/inventory/groups"), api.ids("/inventory/categories")
    for group, names in GROUPS.items():
        for name in names:
            body = {"category_id": categories.get(name)}
            api.create(f"{name} em {group}", f"/inventory/groups/{groups.get(group)}/categories", body)
    return groups, categories


def seed_suppliers(api: Api) -> dict[str, str]:
    print("\nFornecedores:")
    suppliers = api.ids("/inventory/suppliers")
    for name, description, vendor, phone in SUPPLIERS:
        if name in suppliers:
            print(f"  pulou {name} (já existe)")
            continue
        vendors = [{"name": vendor, "phone": phone, "is_primary": True}]
        api.create(name, "/inventory/suppliers", {"name": name, "description": description, "vendors": vendors})
    return api.ids("/inventory/suppliers")


def seed_items(api: Api, groups: dict[str, str], categories: dict[str, str], suppliers: dict[str, str]) -> None:
    print("\nInsumos:")
    group_of = {category: group for group, names in GROUPS.items() for category in names}
    existing = api.ids("/inventory/items?status=all")
    for name, category, unit, minimum, maximum, stock, price, package, prices in ITEMS:
        if name in existing:
            print(f"  pulou {name} (já existe)")
            continue
        body = {
            "name": name,
            "group_id": groups.get(group_of[category]),
            "category_id": categories.get(category),
            "unit": unit,
            "min_stock": minimum,
            "max_stock": maximum,
            "packages": [{"name": package[0], "factor": {"quantity": package[1], "unit": unit}}] if package else [],
            "initial_stock": {"quantity": stock, "unit": unit},
            "initial_cost": {"unit_price": price},
            "is_resale": category == RESALE_CATEGORY,
            "suppliers": [{"supplier_id": suppliers.get(who), "price": value} for who, value in prices.items()],
        }
        api.create(name, "/inventory/items", body)


def recipe_lines(lines: list[tuple], items: dict[str, dict]) -> list[dict]:
    built = []
    for name, gross, *net in lines:
        item = items.get(name, {})
        built.append(
            {
                "inventory_item_id": item.get("id"),
                "unit": item.get("unit"),
                "gross_quantity": gross,
                "net_quantity": net[0] if net else gross,
            }
        )
    return built


def seed_recipes(api: Api) -> None:
    print("\nFichas técnicas:")
    api.create("modos de conservação sugeridos", "/inventory/conservation-modes/suggested")
    modes = api.rows("/inventory/conservation-modes")
    # The shelf lives are the ones of refrigerated food
    mode = next((row for row in modes if "refriger" in row["name"].lower()), modes[0] if modes else None)
    # A category only takes the recipes of the groups it is linked to
    linked = {row["name"]: row for row in api.rows("/recipes/categories")}
    wanted = {recipe[1]: "production" for recipe in SUB_RECIPES} | {dish[1]: "dish" for dish in DISHES}
    for name, group in wanted.items():
        if name not in linked:
            api.create(f"categoria {name}", "/recipes/categories", {"name": name, "group": group})
        elif group not in linked[name]["groups"]:
            path = f"/recipes/categories/{linked[name]['id']}/groups"
            api.create(f"categoria {name} no grupo da ficha", path, {"group": group})
    categories, existing = api.ids("/recipes/categories"), api.ids("/recipes/recipes")

    def create(name: str, body: dict) -> None:
        if name in existing:
            print(f"  pulou {name} (já existe)")
        else:
            api.create(name, "/recipes/recipes", {"name": name, **body})

    items = {row["name"]: row for row in api.rows("/inventory/items?status=all")}
    for name, category, amount, portions, minutes, labor, minimum, maximum, days, steps, lines in SUB_RECIPES:
        body = {
            "recipe_type": "sub_recipe",
            "category_id": categories.get(category),
            "control_unit": "kg",
            "yield_quantity": amount,
            "portions": portions,
            "prep_time_minutes": minutes,
            "steps": steps,
            "items": recipe_lines(lines, items),
            "labor_cost": labor,
            "min_stock": minimum,
            "max_stock": maximum,
            "shelf_lives": [{"conservation_mode_id": mode["id"], "value": days, "unit": "days"}] if mode else None,
        }
        create(name, body)

    # Each sub-recipe creates its semi-prepared item, used by the dishes
    items = {row["name"]: row for row in api.rows("/inventory/items?status=all")}
    for name, category, minutes, labor, markup, price, steps, lines in DISHES:
        body = {
            "recipe_type": "final_dish",
            "category_id": categories.get(category),
            "portions": 1,
            "prep_time_minutes": minutes,
            "steps": steps,
            "items": recipe_lines(lines, items),
            "labor_cost": labor,
            "markup": markup,
            "menu_price": price,
        }
        create(name, body)


def summary(api: Api) -> None:
    items = set(api.ids("/inventory/items?status=all"))
    recipes, suppliers = set(api.ids("/recipes/recipes")), set(api.ids("/inventory/suppliers"))
    wanted = [
        ("Insumos", {row[0] for row in ITEMS}, items),
        ("Fornecedores", {row[0] for row in SUPPLIERS}, suppliers),
        ("Fichas técnicas", {row[0] for row in [*SUB_RECIPES, *DISHES]}, recipes),
    ]
    print()
    for label, names, found in wanted:
        print(f"{label}: {len(names & found)} de {len(names)}")
        api.failures += len(names - found)
    if api.failures:
        sys.exit("Seed incompleta: veja as linhas com ERRO acima.")
    print("Pronto.")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Fill a test company with a demo catalog through the API.")
    parser.add_argument("--api", default="http://localhost:8000/api/v1", help="API base URL, ending in /api/v1")
    parser.add_argument("--email", required=True, help="Admin e-mail of the test company")
    args = parser.parse_args(argv)

    url = urllib.parse.urlparse(args.api)
    is_local = url.hostname in LOCAL_HOSTS
    if not is_local and url.scheme != "https":
        sys.exit("Fora do localhost, use um endereço https: a senha vai na requisição.")

    api = Api(args.api)
    company = login(api, args.email, os.environ.get("SEED_PASSWORD") or getpass.getpass("Senha do admin: "))
    if not is_local:
        confirm_remote(api, company)
    groups, categories = seed_groups(api)
    suppliers = seed_suppliers(api)
    seed_items(api, groups, categories, suppliers)
    seed_recipes(api)
    summary(api)


if __name__ == "__main__":
    main()
