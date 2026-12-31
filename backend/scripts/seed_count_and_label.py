"""Test data for the count and label series: write-off by count (raw items) and by label (semi-prepared).

Uses only the public API (no direct database access), like `seed_verification.py`. Local backend only.
The counts are made by the inventory groups, and the raw loss is declared on a kitchen device paired just
for it, with the cook's PIN.
It is safe to run again: whatever already exists is skipped. The count scenarios are created only when the
company has no count yet (each one carries a `[seed-count]` tag in its instructions); to redo them, use a
new database.

Usage (from the repository root, backend running on localhost:8000):

    SEED_PASSWORD='...' uv run --directory backend python scripts/seed_count_and_label.py

Environment:
    SEED_PASSWORD  required. Password of the three accounts (at least 8 chars, letters, digits and a symbol)
    SEED_ADMIN_EMAIL  default admin.contagem@example.com (registered when it does not exist)
    SEED_CNPJ         default 04.252.011/0001-10 (a valid test CNPJ; use another when it is already registered)
    SEED_API          default http://localhost:8000/api/v1

Accounts (all with SEED_PASSWORD): admin.contagem@, estoque.contagem@ (stockist), cozinha.contagem@ (cook),
all at @example.com. The scenario list is printed at the end.
"""

from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from decimal import Decimal

BASE = os.environ.get("SEED_API", "http://localhost:8000/api/v1")
if urllib.parse.urlparse(BASE).hostname not in ("localhost", "127.0.0.1", "::1"):
    sys.exit(
        f"Recusado: SEED_API aponta para {BASE}. Este seed escreve dados de teste e só roda contra o backend local."
    )
ORIGIN = "http://localhost:5173"
TAG = "[seed-count]"
ADMIN_EMAIL = os.environ.get("SEED_ADMIN_EMAIL", "admin.contagem@example.com")
STOCKIST_EMAIL = "estoque.contagem@example.com"
COOK_EMAIL = "cozinha.contagem@example.com"


# --- HTTP ----------------------------------------------------------------------------------------


def call(
    method: str,
    path: str,
    token: str | None = None,
    body: dict | None = None,
    cookie: str | None = None,
    cookies: list[str] | None = None,
) -> tuple[int, dict]:
    """`cookie` is sent by a paired device; the ones an answer sets are collected in `cookies`."""
    data = json.dumps(body).encode("utf-8") if body is not None else None
    request = urllib.request.Request(BASE + path, data=data, method=method)
    request.add_header("Content-Type", "application/json")
    request.add_header("Origin", ORIGIN)
    if token:
        request.add_header("Authorization", f"Bearer {token}")
    if cookie:
        request.add_header("Cookie", cookie)
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            raw = response.read()
            if cookies is not None:
                cookies.extend(value.split(";")[0] for value in response.headers.get_all("Set-Cookie", []))
            return response.status, json.loads(raw) if raw else {}
    except urllib.error.HTTPError as error:
        raw = error.read()
        try:
            return error.code, json.loads(raw) if raw else {}
        except json.JSONDecodeError:
            return error.code, {
                "error": {"message": raw.decode("utf-8", "replace")[:200]}
            }


def describe(payload: dict) -> str:
    error = payload.get("error", {})
    details = "; ".join(
        f"{d.get('field')}: {d.get('message')}" for d in error.get("details", []) or []
    )
    return f"{error.get('code', '')} {error.get('message', '')} {details}".strip()


def step(label: str, status: int, payload: dict):
    """Prints the outcome; returns the data when the call worked, None otherwise (a skip, not a stop)."""
    if status < 300:
        print(f"  ok   {label}")
        return payload.get("data", True)
    print(f"  skip {label} ({status}: {describe(payload)})")
    return None


def must(label: str, status: int, payload: dict):
    """Like `step`, but the seed cannot go on without it."""
    data = step(label, status, payload)
    if data is None:
        sys.exit(f"Parando: '{label}' é necessário para o resto do seed.")
    return data


def money(value: str | Decimal) -> Decimal:
    return Decimal(str(value))


# --- accounts ------------------------------------------------------------------------------------


def password() -> str:
    value = os.environ.get("SEED_PASSWORD")
    if not value:
        sys.exit(
            "Defina SEED_PASSWORD (a senha das três contas de teste; nada fica gravado neste arquivo)."
        )
    return value


def login(email: str, secret: str) -> str | None:
    status, payload = call(
        "POST", "/auth/login", body={"email": email, "password": secret}
    )
    if status < 300 and "access_token" in payload.get("data", {}):
        return payload["data"]["access_token"]
    return None


def admin_token(secret: str) -> str:
    token = login(ADMIN_EMAIL, secret)
    if token:
        print(f"  ok   admin {ADMIN_EMAIL}")
        return token
    body = {
        "name": "Ana Admin (contagem)",
        "email": ADMIN_EMAIL,
        "phone": "11999990000",
        "password": secret,
        "trade_name": "Restaurante Contagem Teste",
        "cnpj": os.environ.get("SEED_CNPJ", "04.252.011/0001-10"),
        "accept_terms": True,
    }
    status, payload = call("POST", "/auth/register", body=body)
    if (
        status == 409
        and payload.get("error", {}).get("code") == "CNPJ_ALREADY_REGISTERED"
    ):
        others = [
            c
            for c in ("12.345.678/0001-95", "11.223.344/0001-86", "55.667.788/0001-86")
            if c != body["cnpj"]
        ]
        sys.exit(
            f"O CNPJ {body['cnpj']} já está cadastrado neste banco. "
            f"Rode de novo com outro CNPJ válido em SEED_CNPJ, por exemplo {others[0]} (ou {others[1]})."
        )
    must("cadastro do restaurante e do admin", status, payload)
    return payload["data"]["access_token"]


def member_token(admin: str, email: str, name: str, role: str, secret: str) -> str:
    token = login(email, secret)
    if token:
        print(f"  ok   {role} {email}")
        return token
    status, payload = call(
        "POST",
        "/team/members",
        admin,
        {"email": email, "name": name, "phone": None, "role": role},
    )
    data = must(f"funcionário {role}", status, payload)
    status, payload = call(
        "POST",
        "/auth/login",
        body={"email": email, "password": data["temporary_password"]},
    )
    challenge = must(f"primeiro acesso de {email}", status, payload)
    status, payload = call(
        "POST",
        "/auth/change-password",
        body={
            "challenge_token": challenge["challenge_token"],
            "new_password": secret,
            "accept_terms": True,
        },
    )
    return must(f"senha definitiva de {email}", status, payload)["access_token"]


# --- catalog -------------------------------------------------------------------------------------

# name, category, unit, min, max, initial stock, unit price, package (name, factor) or None
RAW_ITEMS = [
    ("Tomate Italiano", "Hortifruti", "kg", "5", "60", "40", "9.00", None),
    ("Cebola Branca", "Hortifruti", "kg", "5", "40", "25", "4.50", None),
    ("Alho", "Hortifruti", "kg", "1", "6", "3", "28.00", None),
    ("Manjericão Fresco", "Hortifruti", "kg", "0.3", "2", "1.2", "38.00", None),
    (
        "Farinha de Trigo Tipo 00",
        "Secos",
        "kg",
        "25",
        "200",
        "100",
        "5.50",
        ("Saco 25 kg", "25"),
    ),
    ("Azeite Extra Virgem", "Secos", "l", "3", "30", "12", "34.50", ("Lata 5 L", "5")),
    ("Sal Refinado", "Secos", "kg", "2", "20", "10", "2.20", None),
    ("Queijo Mussarela", "Laticínios", "kg", "4", "30", "18", "42.00", None),
    (
        "Ovo Branco",
        "Laticínios",
        "un",
        "60",
        "400",
        "120",
        "0.85",
        ("Cartela 30 un", "30"),
    ),
    (
        "Refrigerante Lata 350 ml",
        "Bebidas",
        "un",
        "24",
        "200",
        "48",
        "3.10",
        ("Caixa 12 un", "12"),
    ),
]

# The inventory groups the counts are made by (Stock-Count 53: they replaced the count groups). Each
# category goes to one group; the produced items land in the system group "Preparos"
CATEGORY_GROUPS = {
    "Hortifruti": "Hortifruti do dia",
    "Secos": "Secos e óleos",
    "Laticínios": "Câmara fria",
    "Bebidas": "Bebidas",
}
PRODUCED_GROUP = "Preparos"

# Used by the "no minimum reached" tests: stays below its minimum from the start
BELOW_MINIMUM = (
    "Pimenta Calabresa Moída",
    "Secos",
    "kg",
    "1",
    "5",
    "0.4",
    "52.00",
    None,
)
INACTIVE_ITEM = ("Corante Descontinuado", "Secos", "kg", "1", "5", "2", "15.00", None)

SAUCE = {
    "name": "Molho de Tomate Base",
    "category": "Molhos",
    "control_unit": "kg",
    "yield_quantity": "3",
    "portions": 6,
    "items": [
        ("Tomate Italiano", "kg", "3.2", "2.8"),
        ("Cebola Branca", "kg", "0.5", "0.4"),
        ("Alho", "kg", "0.05", None),
        ("Azeite Extra Virgem", "l", "0.2", None),
        ("Sal Refinado", "kg", "0.03", None),
    ],
}
DOUGH = {
    "name": "Massa de Pizza",
    "category": "Massas",
    "control_unit": "kg",
    "yield_quantity": "8",
    "portions": 16,
    "items": [
        ("Farinha de Trigo Tipo 00", "kg", "5", None),
        ("Azeite Extra Virgem", "l", "0.3", None),
        ("Sal Refinado", "kg", "0.1", None),
    ],
}
DISH = {
    "name": "Pizza Margherita",
    "category": "Pratos",
    "items": [
        ("Massa de Pizza", "kg", "0.25", None),
        ("Molho de Tomate Base", "kg", "0.08", None),
        ("Queijo Mussarela", "kg", "0.15", None),
        ("Manjericão Fresco", "kg", "0.01", None),
    ],
}


def options(token: str, path: str) -> list[dict]:
    status, payload = call("GET", path, token)
    return payload.get("data", []) if status < 300 else []


def find_id(rows: list[dict], name: str) -> str | None:
    return next((row["id"] for row in rows if row.get("name") == name), None)


def all_pages(token: str, path: str) -> list[dict]:
    rows: list[dict] = []
    page = 1
    while True:
        joiner = "&" if "?" in path else "?"
        status, payload = call("GET", f"{path}{joiner}page={page}&page_size=100", token)
        if status >= 300:
            return rows
        data = payload.get("data", [])
        rows += data
        if len(data) < 100:
            return rows
        page += 1


def create_item_groups(token: str, category_rows: list[dict]) -> dict[str, str]:
    for category, name in CATEGORY_GROUPS.items():
        if find_id(options(token, "/inventory/groups/options"), name) is None:
            step(f"grupo {name}", *call("POST", "/inventory/groups", token, {"name": name}))
            group_id = find_id(options(token, "/inventory/groups/options"), name)
            step(
                f"vínculo {category}",
                *call("POST", f"/inventory/groups/{group_id}/categories", token, {"category_id": find_id(category_rows, category)}),
            )
        else:
            print(f"  skip grupo {name} (já existe)")
    return {row["name"]: row["id"] for row in options(token, "/inventory/groups/options")}


def create_items(token: str) -> dict[str, dict]:
    print("Categorias e insumos:")
    categories = {row[1] for row in RAW_ITEMS} | {BELOW_MINIMUM[1], INACTIVE_ITEM[1]}
    for name in sorted(categories):
        step(
            f"categoria {name}",
            *call("POST", "/inventory/categories", token, {"name": name}),
        )
    category_rows = options(token, "/inventory/categories/options")
    # Every item needs a group (Inventory 47), with its category linked to it
    group_ids = create_item_groups(token, category_rows)
    existing = {row["name"] for row in all_pages(token, "/inventory/items?status=all")}
    for name, category, unit, minimum, maximum, stock, price, package in [
        *RAW_ITEMS,
        BELOW_MINIMUM,
        INACTIVE_ITEM,
    ]:
        if name in existing:
            print(f"  skip insumo {name} (já existe)")
            continue
        body = {
            "name": name,
            "group_id": group_ids[CATEGORY_GROUPS[category]],
            "category_id": find_id(category_rows, category),
            "unit": unit,
            "min_stock": minimum,
            "max_stock": maximum,
            "packages": [
                {"name": package[0], "factor": {"quantity": package[1], "unit": unit}}
            ]
            if package
            else [],
            "initial_stock": {"quantity": stock, "unit": unit},
            "initial_cost": {"unit_price": price},
        }
        if name.startswith("Refrigerante"):
            body["is_resale"] = True
        created = step(f"insumo {name}", *call("POST", "/inventory/items", token, body))
        if created and name == INACTIVE_ITEM[0]:
            step(
                "inativar Corante Descontinuado",
                *call(
                    "PATCH",
                    f"/inventory/items/{created['id']}/status",
                    token,
                    {"is_active": False},
                ),
            )
    return {row["name"]: row for row in all_pages(token, "/inventory/items?status=all")}


def create_recipes(token: str, items: dict[str, dict]) -> dict[str, str]:
    print("Fichas técnicas:")
    step(
        "modos de conservação sugeridos",
        *call("POST", "/inventory/conservation-modes/suggested", token),
    )
    modes = options(token, "/inventory/conservation-modes/options")
    mode_id = modes[0]["id"] if modes else None
    step(
        "categorias de ficha sugeridas",
        *call("POST", "/recipes/categories/suggested", token),
    )
    # Each recipe needs its category in the group of its type (groups decision 9)
    for name, group in (
        (SAUCE["category"], "production"),
        (DOUGH["category"], "production"),
        (DISH["category"], "dish"),
    ):
        if find_id(options(token, f"/recipes/categories/options?group={group}"), name):
            continue
        category_id = find_id(options(token, "/recipes/categories/options"), name)
        if category_id is None:
            step(
                f"categoria de ficha {name}",
                *call("POST", "/recipes/categories", token, {"name": name, "group": group}),
            )
        else:
            step(
                f"categoria de ficha {name} no grupo {group}",
                *call("POST", f"/recipes/categories/{category_id}/groups", token, {"group": group}),
            )
    categories = options(token, "/recipes/categories/options")
    existing = {row["name"]: row["id"] for row in all_pages(token, "/recipes/recipes")}

    def lines(spec: list[tuple], semi: dict[str, dict]) -> list[dict]:
        built = []
        for name, unit, gross, net in spec:
            source = items.get(name) or semi.get(name)
            row = {
                "inventory_item_id": source["id"] if source else None,
                "unit": unit,
                "gross_quantity": gross,
            }
            row["net_quantity"] = net or gross
            built.append(row)
        return built

    def sub_recipe(spec: dict) -> None:
        if spec["name"] in existing:
            print(f"  skip ficha {spec['name']} (já existe)")
            return
        body = {
            "recipe_type": "sub_recipe",
            "name": spec["name"],
            "category_id": find_id(categories, spec["category"]),
            "control_unit": spec["control_unit"],
            "yield_quantity": spec["yield_quantity"],
            "portions": spec["portions"],
            "prep_time_minutes": 40,
            "steps": ["Preparar conforme a ficha (dado de teste)."],
            "items": lines(spec["items"], {}),
            "labor_cost": "6.00",
            "losses_cost": "0.00",
            "min_stock": "1",
            "max_stock": "30",
            "shelf_lives": [
                {"conservation_mode_id": mode_id, "value": 3, "unit": "days"}
            ]
            if mode_id
            else None,
        }
        step(
            f"sub-receita {spec['name']}",
            *call("POST", "/recipes/recipes", token, body),
        )

    sub_recipe(SAUCE)
    sub_recipe(DOUGH)

    # The semi-prepared items exist only after their sub-recipes
    refreshed = {
        row["name"]: row for row in all_pages(token, "/inventory/items?status=all")
    }
    if DISH["name"] not in existing:
        body = {
            "recipe_type": "final_dish",
            "name": DISH["name"],
            "category_id": find_id(categories, DISH["category"]),
            "portions": 1,
            "prep_time_minutes": 20,
            "items": lines(DISH["items"], refreshed),
            "steps": ["Abrir a massa, cobrir com molho e queijo, assar."],
            "labor_cost": "4.00",
            "additional_costs": "0.00",
            "other_fees": "0.00",
            "markup": "3.50",
            "menu_price": "49.00",
        }
        step(f"prato {DISH['name']}", *call("POST", "/recipes/recipes", token, body))
    else:
        print(f"  skip prato {DISH['name']} (já existe)")
    return {row["name"]: row["id"] for row in all_pages(token, "/recipes/recipes")}


# --- production, lots and labels -----------------------------------------------------------------


def produce(token: str, recipes: dict[str, str]) -> dict[str, list[dict]]:
    """Orders for both sub-recipes: finished ones (lots with labels) and open ones.

    Returns, per sub-recipe, the labels of its finished lots: [{lot_id, lot_code, labels: [...]}].
    """
    print("Produção:")
    existing = all_pages(token, "/production/orders")
    plan = [
        # recipe, quantity, how it ends: None = stays open; actual yield; portioning (None = whole lot)
        (
            SAUCE["name"],
            "3",
            (
                "3",
                {
                    "kind": "portions",
                    "portion_quantity": "500",
                    "portion_unit": "g",
                    "portion_count": 5,
                },
            ),
        ),
        (SAUCE["name"], "3", ("2.8", None)),
        (DOUGH["name"], "8", ("8", None)),
        (SAUCE["name"], "3", None),
        (DOUGH["name"], "8", None),
    ]
    if any(
        row.get("recipe", {}).get("id")
        in (recipes.get(SAUCE["name"]), recipes.get(DOUGH["name"]))
        for row in existing
    ):
        print("  skip ordens de produção (já existem)")
    else:
        for recipe_name, quantity, ending in plan:
            body = {
                "lines": [{"recipe_id": recipes[recipe_name], "quantity": quantity}]
            }
            created = step(
                f"OP de {recipe_name} ({quantity} kg)",
                *call("POST", "/production/orders", token, body),
            )
            if not created or ending is None:
                continue
            actual, portioning = ending
            completion = {"actual_quantity": actual}
            if portioning:
                completion["portioning"] = portioning
            step(
                f"conclusão da OP ({'porcionada' if portioning else 'lote inteiro'})",
                *call(
                    "POST",
                    f"/production/orders/{created[0]['id']}/completion",
                    token,
                    completion,
                ),
            )

    lots: dict[str, list[dict]] = {SAUCE["name"]: [], DOUGH["name"]: []}
    for lot in all_pages(token, "/inventory/lots"):
        name = lot.get("item", {}).get("name") or lot.get("item_name")
        if name not in lots:
            continue
        status, payload = call("GET", f"/inventory/lots/{lot['id']}/labels", token)
        if status < 300:
            lots[name].append(payload["data"])
    return lots


def cook_pin(cook: str) -> str | None:
    """Sets the cook's PIN, the one the kitchen device asks for."""
    pin = os.environ.get("SEED_COOK_PIN", "2468")
    status, payload = call(
        "PUT", "/operational/me/pin", cook, {"password": password(), "pin": pin}
    )
    return pin if step("PIN do cozinheiro", status, payload) is not None else None


def declare_loss(admin: str, cook: str, item_id: str) -> None:
    """A raw loss is declared only on the kitchen device, with the PIN (Operational 09): a device
    paired just for it, revoked right after."""
    pin = cook_pin(cook)
    created = step(
        "aparelho temporário para a perda",
        *call("POST", "/operational/devices", admin, {"name": "Seed: perda declarada"}),
    )
    if not pin or not created:
        return
    cookies: list[str] = []
    paired = step(
        "pareamento do aparelho temporário",
        *call("POST", "/operational/pair", body={"code": created["pairing_code"]["code"]}, cookies=cookies),
    )
    if paired:
        cookie = "; ".join(cookies)
        status, payload = call("GET", "/operational/operators", cookie=cookie)
        operator = next((row for row in payload.get("data", []) if row["name"] == "Caio Cozinheiro"), None)
        step(
            "perda declarada pelo cozinheiro (tomate)",
            *call(
                "POST",
                "/operational/inventory/declared-losses",
                cookie=cookie,
                body={
                    "operator_id": operator["id"] if operator else None,
                    "pin": pin,
                    "item_id": item_id,
                    "quantity": "0.5",
                    "unit": "kg",
                    "cause": "spoiled",
                    "justification": "Caixa amassada",
                },
            ),
        )
    device_id = created["device"]["id"] if "device" in created else created["id"]
    step("revogar o aparelho temporário", *call("POST", f"/operational/devices/{device_id}/revoke", admin))


def movements(admin: str, cook: str, items: dict[str, dict]) -> None:
    print("Movimentações e perdas:")
    status, existing = call("GET", "/inventory/movements?page=1&page_size=100", admin)
    text = json.dumps(existing) if status < 300 else ""
    if "Compra de teste (seed contagem)" not in text:
        step(
            "compra de mussarela",
            *call(
                "POST",
                "/inventory/movements",
                admin,
                {
                    "movement_type": "purchase",
                    "item_id": items["Queijo Mussarela"]["id"],
                    "quantity": "6",
                    "unit": "kg",
                    "cost": {"unit_price": "44.00"},
                    "reason": "Compra de teste (seed contagem)",
                },
            ),
        )
    else:
        print("  skip movimentações (já existem)")
    if "Caixa amassada" not in text:
        declare_loss(admin, cook, items["Tomate Italiano"]["id"])
    else:
        print("  skip perda declarada (já existe)")


# --- counts ----------------------------------------------------------------------------------------

class Count:
    """One count being driven through the API: reads the items, measures, reads labels, submits."""

    def __init__(self, token: str, execution: dict) -> None:
        self.token = token
        self.id = execution["id"]
        self.code = execution["code"]

    def items(self) -> dict[str, dict]:
        return {
            row["item"]["name"]: row
            for row in all_pages(self.token, f"/stock-count/executions/{self.id}/items")
        }

    def measure(self, name: str, parts: list[dict], label: str = "") -> bool:
        row = self.items()[name]
        status, payload = call(
            "PATCH",
            f"/stock-count/executions/{self.id}/items/{row['id']}",
            self.token,
            {"version": row["version"], "measurements": parts},
        )
        return step(f"{self.code}: {label or name}", status, payload) is not None

    def measure_unit(
        self, name: str, quantity: Decimal, unit: str, label: str = ""
    ) -> bool:
        return self.measure(
            name, [{"quantity": f"{quantity:.3f}", "unit": unit}], label
        )

    def read_label(self, code: str, weight: str | None = None, qr: tuple[str, int] | None = None) -> bool:
        """The admin may type the code; the stockist and the cook read by QR (lot and portion)."""
        body: dict = {"code": code} if qr is None else {"lot_id": qr[0], "portion_number": qr[1]}
        if weight is not None:
            body.update({"weight": weight, "weight_unit": "kg"})
        status, payload = call(
            "POST", f"/stock-count/executions/{self.id}/labels", self.token, body
        )
        return step(f"{self.code}: etiqueta {code}", status, payload) is not None

    def exclude(self, name: str, reason: str) -> bool:
        row = self.items()[name]
        body = {"version": row["version"], "reason": reason}
        status, payload = call(
            "POST",
            f"/stock-count/executions/{self.id}/items/{row['id']}/exclude",
            self.token,
            body,
        )
        return step(f"{self.code}: excluir {name}", status, payload) is not None

    def submit(self, admin: str | None = None) -> bool:
        """Each card is sent by its responsible; then the admin finalizes (ADR-004 decision 193)."""
        status, payload = call("GET", f"/stock-count/executions/{self.id}", self.token)
        for card in payload.get("data", {}).get("groups", []) if status < 300 else []:
            if card.get("submitted_at") is None:
                step(
                    f"{self.code}: enviar cartão {card['name']}",
                    *call("POST", f"/stock-count/executions/{self.id}/cards/{card['id']}/submit", self.token, {}),
                )
        finalized = call("POST", f"/stock-count/executions/{self.id}/submit", admin or self.token, {})
        return step(f"{self.code}: finalizar", *finalized) is not None


def stock_of(token: str) -> dict[str, Decimal]:
    return {
        row["name"]: Decimal(row["stock"])
        for row in all_pages(token, "/inventory/items?status=all")
    }


def new_count(token: str, body: dict, tag: str) -> Count | None:
    # Every count has a name (ADR-004 decision 188)
    body = {"name": f"Teste: {tag}", **body, "instructions": f"{TAG} {tag}"}
    created = step(
        f"contagem: {tag}", *call("POST", "/stock-count/executions", token, body)
    )
    return Count(token, created) if created else None


def label_codes(lots: dict[str, list[dict]], name: str) -> list[tuple[str, str, tuple[str, int]]]:
    """(label code, kind, QR) of every label still stored, lot by lot."""
    codes = []
    for lot in lots.get(name, []):
        for label in lot["labels"]:
            if label["status"] == "stored":
                codes.append((label["label_code"], label["label"], (lot["lot_id"], label["portion_number"])))
    return codes


def unread_labels(token: str, execution_id: str) -> list[dict]:
    """Labels still in stock that the count did not read: validation needs each one classified."""
    status, payload = call(
        "GET", f"/stock-count/executions/{execution_id}/pendings", token
    )
    if status >= 300:
        return []
    return [
        {"portion_id": row["label"]["portion_id"]}
        for row in payload["data"]["unread_labels"]
    ]


def run_counts(
    admin: str,
    stockist: str,
    items: dict[str, dict],
    groups: dict[str, str],
    responsibles: dict[str, str],
    lots: dict[str, list[dict]],
) -> list[tuple[str, str]]:
    """The scenarios. Returns [(code, what to test)] for the final summary."""
    print("Contagens:")
    if all_pages(admin, "/stock-count/executions"):
        print("  skip contagens (já existem; para refazer, use um banco novo)")
        return []
    summary: list[tuple[str, str]] = []
    stock = stock_of(admin)
    sauce_labels = label_codes(lots, SAUCE["name"])
    dough_labels = label_codes(lots, DOUGH["name"])
    flour = items["Farinha de Trigo Tipo 00"]
    sack = next(
        (p["id"] for p in flour.get("packages", []) if p.get("name") == "Saco 25 kg"),
        None,
    )

    # 1) Validated and reversed: history with "Estornada", and proof that the reversal restores the stock
    count = new_count(
        admin,
        {
            "scope": "items",
            "item_ids": [
                items[n]["id"]
                for n in (
                    "Farinha de Trigo Tipo 00",
                    "Azeite Extra Virgem",
                    "Sal Refinado",
                )
            ],
            "modality": "open",
            "start": True,
        },
        "validada e estornada",
    )
    if count:
        flour_parts = (
            [{"quantity": "3", "package_id": sack}, {"quantity": "21", "unit": "kg"}]
            if sack
            else [{"quantity": "96", "unit": "kg"}]
        )
        count.measure(
            "Farinha de Trigo Tipo 00",
            flour_parts,
            "farinha: 3 sacos e 21 kg (4 kg a menos)",
        )
        count.measure_unit(
            "Azeite Extra Virgem",
            stock["Azeite Extra Virgem"] - Decimal("1.5"),
            "l",
            "azeite: 1,5 l a menos",
        )
        count.measure_unit(
            "Sal Refinado",
            stock["Sal Refinado"] + Decimal("0.004"),
            "kg",
            "sal: 4 g a mais (dentro da tolerância)",
        )
        if count.submit():
            validated = step(
                f"{count.code}: validar e baixar",
                *call(
                    "POST",
                    f"/stock-count/executions/{count.id}/validate",
                    admin,
                    {"purchases_attested": True},
                ),
            )
            if validated:
                step(
                    f"{count.code}: estornar",
                    *call(
                        "POST",
                        f"/stock-count/executions/{count.id}/reversal",
                        admin,
                        {"password": password(), "reason": "Estorno de teste (seed)"},
                    ),
                )
        summary.append(
            (
                count.code,
                "Validada e estornada: confira o histórico e que os saldos de farinha, azeite e sal voltaram ao inicial",
            )
        )
    stock = stock_of(admin)

    # 2) Complete count of everything, validated: the stock is written off by the count
    count = new_count(
        admin,
        {"scope": "all", "modality": "blind", "start": True},
        "completa e validada",
    )
    if count:
        deltas = {
            "Tomate Italiano": "-1.800",
            "Cebola Branca": "0.000",
            "Alho": "-0.120",
            "Manjericão Fresco": "0.004",
            "Farinha de Trigo Tipo 00": "-1.000",
            "Azeite Extra Virgem": "0.000",
            "Sal Refinado": "-0.300",
            "Pimenta Calabresa Moída": "0.000",
            "Corante Descontinuado": "-0.500",  # inactive with a balance: a complete count holds it (decision 115)
            "Queijo Mussarela": "-0.650",
            "Ovo Branco": "-6",
            "Refrigerante Lata 350 ml": "0",
        }
        for name, delta in deltas.items():
            unit = items[name]["unit"]
            count.measure_unit(
                name,
                max(stock[name] + Decimal(delta), Decimal(0)),
                unit,
                f"{name}: {delta}",
            )
        # The sauce: every label of the first lot but the last portion, and the whole-lot pot weighed lighter
        for code, label, _ in sauce_labels:
            if code.endswith("-5"):
                continue  # portion 5 not read: "sem leitura", written off with the count
            count.read_label(code, "2.600" if label == "Lote inteiro" else None)
        for code, label, _ in dough_labels:
            count.read_label(code, "7.900" if label == "Lote inteiro" else None)
        if count.submit():
            causes = []
            by_name = count.items()
            for name, cause in (
                ("Tomate Italiano", "waste"),
                ("Alho", "unlogged_consumption"),
                ("Queijo Mussarela", "breakage"),
            ):
                if name in by_name:
                    causes.append({"item_id": by_name[name]["id"], "cause": cause})
            step(
                f"{count.code}: validar e baixar",
                *call(
                    "POST",
                    f"/stock-count/executions/{count.id}/validate",
                    admin,
                    {
                        "purchases_attested": True,
                        "causes": causes,
                        # "Saída sem leitura": the portion 5 is not read and leaves with the count
                        "unread_labels": unread_labels(admin, count.id),
                    },
                ),
            )
        summary.append(
            (
                count.code,
                "Completa e validada, cega: o bruto baixou pela contagem e o molho pelas etiquetas (porção 5 sem leitura). Veja Resultado, Relatório e CMV",
            )
        )
    stock = stock_of(admin)

    # 3) Awaiting validation with everything that stops or warns: the main one to test "Validar e baixar"
    sauce_used = next(
        (code for code, _, _ in sauce_labels if code.endswith("-2")), None
    )
    if sauce_used:
        # A label used in the kitchen and still read in the count: the admin returns it or explains it
        lot_id = lots[SAUCE["name"]][0]["lot_id"]
        step(
            "etiqueta usada na cozinha (porção 2 do molho)",
            *call(
                "POST",
                "/inventory/label-uses",
                admin,
                {"lot_id": lot_id, "portion_number": 2},
            ),
        )
    count = new_count(
        admin,
        {
            "scope": "item_groups",
            "item_group_ids": [
                groups["Hortifruti do dia"],
                groups["Câmara fria"],
                groups[PRODUCED_GROUP],
            ],
            "modality": "open",
            "responsible_id": responsibles["stockist"],
            "start": True,
        },
        "aguardando validação, com pendências e avisos",
    )
    if count:
        measured = stock_of(admin)
        count_stockist = Count(stockist, {"id": count.id, "code": count.code})
        count_stockist.measure_unit(
            "Tomate Italiano",
            measured["Tomate Italiano"] - Decimal("2.500"),
            "kg",
            "tomate: 2,5 kg a menos (a perda declarada explica 0,5)",
        )
        count_stockist.measure_unit(
            "Cebola Branca",
            measured["Cebola Branca"] + Decimal("3.000"),
            "kg",
            "cebola: 3 kg a MAIS (sobra acima da tolerância)",
        )
        count_stockist.measure_unit(
            "Alho", measured["Alho"], "kg", "alho: sem diferença"
        )
        Count(admin, {"id": count.id, "code": count.code}).exclude(
            "Manjericão Fresco", "Não foi encontrado na câmara; contar de novo amanhã"
        )
        count_stockist.measure_unit(
            "Queijo Mussarela",
            measured["Queijo Mussarela"] - Decimal("0.200"),
            "kg",
            "mussarela: 200 g a menos",
        )
        count_stockist.measure(
            "Ovo Branco",
            [{"quantity": "3", "unit": "un"}],
            "ovo: 3 un (mede errado de propósito: falta muito)",
        )
        for code, _, qr in sauce_labels[:4]:  # includes the used portion 2
            count_stockist.read_label(code, qr=qr)
        for code, label, qr in sauce_labels:
            if label == "Lote inteiro":
                count_stockist.read_label(code, "2.700", qr=qr)
        if dough_labels:
            count_stockist.read_label(dough_labels[0][0], "7.900", qr=dough_labels[0][2])
        # A purchase after the marker of the cheese: warns the admin before validating
        step(
            "compra de mussarela depois do marcador",
            *call(
                "POST",
                "/inventory/movements",
                admin,
                {
                    "movement_type": "purchase",
                    "item_id": items["Queijo Mussarela"]["id"],
                    "quantity": "2",
                    "unit": "kg",
                    "cost": {"unit_price": "43.00"},
                    "reason": "Compra depois da contagem começar (seed contagem)",
                },
            ),
        )
        count_stockist.submit(admin)
        summary.append(
            (
                count.code,
                "Aguardando validação: sobra acima da tolerância (cebola), etiqueta já usada lida (porção 2), insumo excluído, OPs abertas e compra depois do marcador. Tente validar sem resolver as pendências",
            )
        )

    # 4) In progress, blind, assigned to the stockist, half measured
    count = new_count(
        admin,
        {
            "scope": "item_groups",
            "item_group_ids": [groups["Secos e óleos"]],
            "modality": "blind",
            "responsible_id": responsibles["stockist"],
            "start": True,
        },
        "em andamento, cega, com a estoquista",
    )
    if count:
        mine = Count(stockist, {"id": count.id, "code": count.code})
        mine.measure_unit("Sal Refinado", stock["Sal Refinado"], "kg", "sal: medido")
        mine.measure_unit(
            "Azeite Extra Virgem",
            stock["Azeite Extra Virgem"] + Decimal("0.5"),
            "l",
            "azeite: medido",
        )
        summary.append(
            (
                count.code,
                "Em andamento (cega) com a estoquista: dois de quatro insumos medidos. Entre como estoquista e termine",
            )
        )

    # 5) Draft (not started) and 6) cancelled
    new_count(
        admin,
        {
            "scope": "items",
            "item_ids": [
                items["Refrigerante Lata 350 ml"]["id"],
                items["Ovo Branco"]["id"],
            ],
            "modality": "blind",
            "start": False,
        },
        "rascunho",
    )
    summary.append(("(rascunho)", "Contagem criada e não iniciada: Bebidas e ovo"))
    cancelled = new_count(
        admin,
        {
            "scope": "items",
            "item_ids": [items["Alho"]["id"]],
            "modality": "blind",
            "start": True,
        },
        "cancelada",
    )
    if cancelled:
        step(
            f"{cancelled.code}: cancelar",
            *call(
                "POST",
                f"/stock-count/executions/{cancelled.id}/cancel",
                admin,
                {"reason": "Cancelada de propósito (seed)"},
            ),
        )
        summary.append((cancelled.code, "Cancelada"))
    return summary


def kitchen_device(admin: str, cook: str) -> list[str]:
    print("Aparelho da cozinha e PIN:")
    lines = []
    pin = cook_pin(cook)
    if pin:
        lines.append(f"PIN do Caio Cozinheiro: {pin}")
    status, payload = call("GET", "/operational/devices", admin)
    devices = payload.get("data", []) if status < 300 else []
    device = next(
        (d for d in devices if d["name"] == "Tablet da Cozinha (teste)"), None
    )
    if device is None:
        created = step(
            "aparelho Tablet da Cozinha (teste)",
            *call(
                "POST",
                "/operational/devices",
                admin,
                {"name": "Tablet da Cozinha (teste)"},
            ),
        )
        if created:
            lines.append(
                f"Código de pareamento do tablet: {created['pairing_code']['code']} (vence em {created['pairing_code']['expires_at']})"
            )
    else:
        print(
            "  skip aparelho (já existe; gere outro código em Equipe > Aparelhos se precisar)"
        )
    return lines


def main() -> None:
    secret = password()
    print("Contas:")
    admin = admin_token(secret)
    stockist = member_token(
        admin, STOCKIST_EMAIL, "Estela Estoquista", "stockist", secret
    )
    cook = member_token(admin, COOK_EMAIL, "Caio Cozinheiro", "cook", secret)
    items = create_items(admin)
    recipes = create_recipes(admin, items)
    items = {
        row["name"]: row for row in all_pages(admin, "/inventory/items?status=all")
    }  # now with the semi-prepared ones
    lots = produce(admin, recipes)
    movements(admin, cook, items)
    responsibles = {
        row["role"]: row["id"] for row in options(admin, "/stock-count/responsibles")
    }
    if not {"admin", "stockist"} <= responsibles.keys():
        sys.exit(
            "A estoquista e o cozinheiro de teste pertencem a outra empresa deste banco "
            f"({STOCKIST_EMAIL}). Use o admin original (SEED_ADMIN_EMAIL) ou um banco limpo."
        )
    groups = {row["name"]: row["id"] for row in options(admin, "/inventory/groups/options")}
    summary = run_counts(admin, stockist, items, groups, responsibles, lots)
    device_lines = kitchen_device(admin, cook)

    print("\n" + "=" * 78)
    print("Pronto. Entre com a senha de SEED_PASSWORD:")
    print(f"  admin     {ADMIN_EMAIL}")
    print(f"  estoquista {STOCKIST_EMAIL}")
    print(f"  cozinheiro {COOK_EMAIL}")
    for line in device_lines:
        print(f"  {line}")
    if summary:
        print("\nContagens criadas:")
        for code, what in summary:
            print(f"  {code}: {what}")


if __name__ == "__main__":
    main()
