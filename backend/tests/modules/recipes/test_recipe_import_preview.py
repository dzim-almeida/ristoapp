"""POST /api/v1/recipes/recipes/import/preview (Tech-spec 26)."""

from decimal import Decimal

import pytest
from openpyxl import Workbook
from sqlalchemy import func, select

from src.modules.inventory.database.model import InventoryItem
from src.modules.recipes.database.model import Recipe, RecipeType
from src.modules.recipes.services.import_layout import DISHES, LINES
from tests.modules.recipes.conftest import RECIPES_URL, item_ref
from tests.modules.recipes.import_workbook import blank_book, dish, fill, kept, line, production, save, workbook
from tests.modules.recipes.test_recipe_costing import count_queries

pytestmark = pytest.mark.anyio

URL = f"{RECIPES_URL}/import/preview"
D = Decimal


@pytest.fixture
async def kitchen(make_item, add_balance, make_recipe_category, make_conservation_mode) -> dict:
    """Items with cost, one category of each group and one mode (3 days, up to 5)."""
    items = {}
    for name, fields in {
        "Tomate": {"correction_factor": D("1.25")},
        "Cebola": {},
        "Queijo": {},
        "Azeite": {"base_unit": "ml", "unit": "l"},
        "Ovo": {"base_unit": "un", "unit": "un"},
    }.items():
        items[name] = await make_item(name=name, **fields)
        await add_balance(items[name], 1000, D("0.01"))
    return items | {
        "bases": await make_recipe_category(name="Bases", groups=("production",)),
        "massas": await make_recipe_category(name="Massas", groups=("dish",)),
        "mode": await make_conservation_mode(),
    }


async def _post(client, headers, data: bytes, **form):
    return await client.post(URL, files={"file": ("fichas.xlsx", data)}, data=form, headers=headers)


@pytest.fixture
def preview(client, as_admin):
    async def send(data: bytes | None = None, headers=None, **rows) -> dict:
        response = await _post(client, headers or as_admin, data if data is not None else workbook(**rows))
        assert response.status_code == 200, response.text
        return response.json()["data"]

    return send


def problems(recipe: dict, key: str = "errors") -> list[tuple]:
    return [(issue["sheet"], issue["lines"], issue["field"], issue["message"]) for issue in recipe[key]]


def messages(recipe: dict, key: str = "errors") -> list[str]:
    return [issue["message"] for issue in recipe[key]]


async def test_a_production_and_the_dish_that_uses_it(kitchen, preview, db_session):
    """Tech-spec 26 · case 14."""
    data = await preview(
        productions=[production()],
        dishes=[dish()],
        lines=[line("Molho", "Tomate", 9), line("lasanha", "MOLHO", 2), line("Lasanha", "Queijo", 800, "g")],
        shelf_lives=[kept()],
    )

    [sauce], [lasagna] = data["productions"], data["dishes"]
    assert (sauce["id"], sauce["line"], sauce["status"], sauce["uses"], sauce["errors"]) == (1, 5, "ready", [], [])
    assert (sauce["category"], sauce["control_unit"], sauce["yield_quantity"], sauce["portions"]) == ("Bases", "kg", "8.000", 1)
    assert sauce["shelf_lives"] == [
        {"mode": "Refrigerado", "shelf_life": {"value": 3, "unit": "days", "hours": 72}, "is_mode_default": False}
    ]
    assert (lasagna["id"], lasagna["status"], lasagna["uses"], lasagna["items_count"]) == (2, "ready", [1], 2)
    assert [(row["name"], row["from_file"]) for row in lasagna["items"]] == [("Molho", True), ("Queijo", False)]
    assert data["missing_items"] == data["unassigned"] == []
    assert len(data["file_hash"]) == 64
    # Nothing is written
    assert await db_session.scalar(select(func.count()).select_from(Recipe)) == 0
    assert await db_session.scalar(select(func.count()).where(InventoryItem.name == "Molho")) == 0


async def test_a_dish_of_eight_is_divided(kitchen, preview):
    """Case 15."""
    data = await preview(
        dishes=[dish(batch_dishes=8, labor_cost=40, additional_costs=16)],
        lines=[line("Lasanha", "Cebola", 1.2), line("Lasanha", "Queijo", 0.05)],
    )

    [lasagna] = data["dishes"]
    assert (lasagna["batch_dishes"], lasagna["menu_price"]) == (8, "49.90")
    assert lasagna["labor_cost"] == {"sheet": "40.00", "value": "5.00"}
    assert lasagna["additional_costs"] == {"sheet": "16.00", "value": "2.00"}
    onion, cheese = lasagna["items"]
    assert (onion["sheet_quantity"], onion["sheet_unit"], onion["gross_quantity"], onion["unit"]) == ("1.200", "kg", "0.150", "kg")
    assert (cheese["sheet_quantity"], cheese["sheet_unit"], cheese["gross_quantity"], cheese["unit"]) == ("0.050", "kg", "6.250", "g")


async def test_columns_are_found_by_the_hidden_key(kitchen, preview):
    """Case 16: another order and another title, and a column the person added."""
    book = blank_book()
    fill(book, dishes=[dish()], lines=[line("Lasanha", "Cebola", 2)])
    page = book[LINES.title]
    for row in range(1, 8):
        first, fourth = page.cell(row, 1).value, page.cell(row, 4).value
        page.cell(row, 1).value, page.cell(row, 4).value = fourth, first
    page["A4"].value, page["J4"].value, page["J5"].value = "Outro título", "Minhas notas", "conferir"

    [lasagna] = (await preview(save(book)))["dishes"]

    assert (lasagna["status"], lasagna["items"][0]["gross_quantity"]) == ("ready", "2.000")


def _without_key() -> bytes:
    book = fill(blank_book(), dishes=[dish()])
    book[DISHES.title]["C3"].value = None
    return save(book)


def _repeated_key() -> bytes:
    book = fill(blank_book(), dishes=[dish()])
    book[DISHES.title]["K3"].value = "dishes.name"
    return save(book)


def _version(number: int) -> bytes:
    book = fill(blank_book(), dishes=[dish()])
    book["_ristoapp"]["B2"].value = number
    return save(book)


def _version_one() -> bytes:
    """A file of the first version, as people downloaded it: the names of the sheets were others."""
    book = fill(blank_book(), dishes=[dish()], lines=[line("Lasanha", "Queijo")])
    book["_ristoapp"]["B2"].value = 1
    book["Preparos"].title, book["Insumos"].title = "Produções", "Ingredientes"
    return save(book)


def _without_sheet(title: str) -> bytes:
    book = fill(blank_book(), dishes=[dish()])
    del book[title]
    return save(book)


def _blocks() -> bytes:
    """The template in blocks, replaced by this one."""
    book = Workbook()
    for row in (["Ficha técnica:", "Prato"], ["Rendimento:", 4], ["Item Insumo", "Unidade de Medida", "Quantidade Bruta"]):
        book.active.append(row)
    return save(book)


@pytest.mark.parametrize(
    "make_file",
    [
        _without_key, _repeated_key, _version_one, lambda: _version(1), lambda: _version(3), _blocks,
        lambda: _without_sheet("Conservação"), lambda: _without_sheet("_ristoapp"),
    ],
)
async def test_files_out_of_the_model(client, as_admin, kitchen, make_file):
    """Case 17."""
    response = await _post(client, as_admin, make_file())

    assert response.status_code == 422
    assert response.json()["error"] == {
        "code": "IMPORT_TEMPLATE_INVALID",
        "message": "Este arquivo não está no modelo atual. Baixe o modelo novo e copie os dados para ele. Nada foi cadastrado.",
        "field": "file",
        "details": [],
    }


async def test_requests_that_cannot_be_read(client, as_admin, kitchen):
    """Case 18."""
    async def code(**request) -> str:
        response = await client.post(URL, headers=as_admin, **request)
        assert response.status_code == 422, response.text
        return response.json()["error"]["code"]

    good = workbook(dishes=[dish()])
    assert await code(files={"file": ("fichas.csv", b"nome;categoria\nx;y")}) == "IMPORT_FILE_UNSUPPORTED"
    assert await code(files={"file": ("a.xlsx", b"PK\x03\x04" + b"0" * (5 * 1024 * 1024))}) == "IMPORT_FILE_TOO_LARGE"
    assert await code(files={"file": ("a.xlsx", b"0" * (6 * 1024 * 1024))}) == "IMPORT_FILE_TOO_LARGE"
    assert await code(files={"other": ("a.xlsx", good)}) == "IMPORT_FILE_REQUIRED"
    assert await code(files={"file": ("a.xlsx", good)}, data={"mapping": "{}"}) == "IMPORT_REQUEST_INVALID"
    assert await code(files=[("file", ("a.xlsx", good)), ("file", ("b.xlsx", good))]) == "IMPORT_REQUEST_INVALID"
    assert await code(json={"file": "x"}) == "IMPORT_REQUEST_INVALID"


async def test_the_limit_of_recipes(client, as_admin, preview, kitchen):
    """Case 19."""
    dishes = [dish(f"Prato {index}") for index in range(100)]
    productions = [production(f"Molho {index}") for index in range(100)]

    data = await preview(productions=productions, dishes=dishes)
    response = await _post(client, as_admin, workbook(productions=[*productions, production("Mais um")], dishes=dishes))

    assert len(data["productions"]) + len(data["dishes"]) == 200
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "IMPORT_TOO_MANY_RECIPES"
    assert response.json()["error"]["message"] == "O arquivo tem 201 fichas e o limite é 200. Divida em dois arquivos."


async def test_an_empty_template(client, as_admin):
    """Case 20: lines in the other sheets alone are not recipes."""
    for data in (workbook(), workbook(lines=[line("Molho", "Tomate")])):
        response = await _post(client, as_admin, data)
        assert (response.status_code, response.json()["error"]["code"]) == (422, "IMPORT_EMPTY")


async def test_every_error_comes_at_once(kitchen, preview):
    """Case 21."""
    data = await preview(
        dishes=[dish(category="Outra", menu_price="caro", markup=-1)],
        lines=[line("Lasanha", "Funghi"), line("Lasanha", "Queijo", "1.500", "g")],
        steps=[{"recipe": "Lasanha"}],
    )

    [lasagna] = data["dishes"]
    assert lasagna["status"] == "error"
    assert (lasagna["menu_price"], lasagna["markup"], lasagna["category"]) == (None, None, "Outra")
    assert problems(lasagna) == [
        ("Pratos", [5], "Categoria", "“Outra” não existe no grupo Pratos. Cadastre a categoria em Categorias de Ficha."),
        ("Pratos", [5], "Preço de venda (R$)", "“caro” não é um número. Digite só o número."),
        ("Pratos", [5], "Markup", "Digite um valor maior que zero."),
        ("Insumos", [5], "Insumo ou preparo", "“Funghi” não está no Estoque nem nos preparos deste arquivo."),
        (
            "Insumos", [6], "Quantidade bruta",
            "“1.500” foi digitado como texto e pode ser 1500 ou 1,5. Digite o número outra vez.",
        ),
        ("Modo de preparo", [5], "Passo", "Escreva o passo ou apague a linha."),
    ]


async def test_required_fields_of_each_sheet(kitchen, preview):
    """Case 22: a row without a name is still a recipe."""
    data = await preview(
        productions=[{"portions": 4}, production("Caldo")],
        dishes=[{"serving_container": "Marmita"}, {"name": "X", "category": "Massas", "menu_price": 10, "markup": 3}],
        lines=[{"recipe": "Caldo", "net": 1}],
        shelf_lives=[{"recipe": "Caldo", "value": 3, "unit": "dias"}],
    )

    nameless, broth = data["productions"]
    assert nameless["name"] == "(sem nome)"
    required = "Preencha este campo."
    assert problems(nameless) == [
        *[("Preparos", [5], title, required) for title in ("Nome do preparo", "Categoria", "Unidade", "Quantidade produzida")],
        ("Preparos", [5], None, "Lance ao menos 1 insumo na aba Insumos."),
        ("Preparos", [5], None, "Lance ao menos 1 modo na aba Conservação."),
    ]
    assert problems(broth) == [
        *[("Insumos", [5], title, required) for title in ("Insumo ou preparo", "Unidade", "Quantidade bruta")],
        ("Conservação", [5], "Modo de conservação", required),
    ]
    assert messages(data["dishes"][0])[:3] == [required] * 3
    assert messages(data["dishes"][1])[0] == "Use pelo menos 2 letras."


async def test_a_missing_item_used_twice(kitchen, preview):
    """Case 23."""
    data = await preview(
        dishes=[dish(), dish("Risoto")],
        lines=[line("Lasanha", "Funghi secchi"), line("Risoto", "Cebola"), line("Risoto", "funghi  SECCHI"), line("Risoto", "Pinoli")],
    )

    assert data["missing_items"] == [
        {"name": "Funghi secchi", "recipes": ["Lasanha", "Risoto"], "lines": [5, 7]},
        {"name": "Pinoli", "recipes": ["Risoto"], "lines": [8]},
    ]
    assert [recipe["status"] for recipe in data["dishes"]] == ["error", "error"]


async def test_an_inactive_item(kitchen, preview, make_item):
    """Case 24."""
    await make_item(name="Creme", is_active=False)

    data = await preview(dishes=[dish()], lines=[line("Lasanha", "Creme")])

    assert messages(data["dishes"][0]) == ["“Creme” está inativo. Reative no Estoque ou use outro insumo."]
    assert data["missing_items"] == []


async def test_a_dish_as_an_ingredient(kitchen, preview, make_recipe):
    """Case 25: of the file and of the system."""
    await make_recipe("Pizza", lines=[(kitchen["Queijo"], 100)])

    data = await preview(
        dishes=[dish(), dish("Risoto")], lines=[line("Lasanha", "Risoto"), line("Lasanha", "Pizza"), line("Risoto", "Queijo")]
    )

    assert messages(data["dishes"][0]) == [
        "“Risoto” é um prato e não pode entrar em outra ficha.",
        "“Pizza” é um prato e não pode entrar em outra ficha.",
    ]
    assert data["missing_items"] == []


async def test_net_quantity_and_factor(kitchen, preview):
    """Case 26: net, factor, none of them (the item's factor) and both in agreement."""
    data = await preview(
        dishes=[dish()],
        lines=[
            line("Lasanha", "Queijo", 1, net=0.8),
            line("Lasanha", "Cebola", 1, correction_factor=1.6),
            line("Lasanha", "Tomate", 1),
            line("Lasanha", "Azeite", 1, "L", net=0.5, correction_factor=2),
        ],
    )

    [lasagna] = data["dishes"]
    assert lasagna["status"] == "ready"
    assert [(row["net_quantity"], row["correction_factor"]) for row in lasagna["items"]] == [
        ("0.800", "1.25"), ("0.625", "1.60"), ("0.800", "1.25"), ("0.500", "2.00"),
    ]


async def test_net_and_factor_in_disagreement(kitchen, preview):
    """Cases 27 and 28."""
    data = await preview(
        dishes=[dish()],
        lines=[
            line("Lasanha", "Queijo", 500, "g", net=435, correction_factor=1.3),
            line("Lasanha", "Cebola", 1, correction_factor=0.9),
            line("Lasanha", "Tomate", 1, net=2),
        ],
    )

    assert problems(data["dishes"][0]) == [
        (
            "Insumos", [5], "Fator de correção",
            "Bruta de 500 g com líquida de 435 g dá fator 1,15, mas a planilha tem 1,30. Deixe só um dos dois.",
        ),
        ("Insumos", [6], "Fator de correção", "Digite um valor de 1 a 99,99."),
        ("Insumos", [7], "Quantidade líquida", "A quantidade líquida não pode ser maior que a bruta."),
    ]


async def test_a_repeated_ingredient_is_added_up(kitchen, preview):
    """Case 29."""
    data = await preview(
        dishes=[dish(batch_dishes=2)],
        lines=[
            line("Lasanha", "Queijo", 30, "g", net=20), line("Lasanha", "Cebola", 1), line("Lasanha", "queijo", 0.1),
            line("Lasanha", "Cebola", 0.5), line("Lasanha", "Cebola", 0.5),
        ],
    )

    [lasagna] = data["dishes"]
    assert (lasagna["status"], lasagna["items_count"]) == ("warning", 2)
    cheese, onion = lasagna["items"]
    assert (cheese["sheet_quantity"], cheese["sheet_unit"], cheese["gross_quantity"], cheese["net_quantity"]) == (
        "130.000", "g", "65.000", "60.000",
    )
    assert (onion["sheet_quantity"], onion["sheet_unit"], onion["gross_quantity"]) == ("2.000", "kg", "1.000")
    assert problems(lasagna, "warnings") == [
        ("Insumos", [5, 7], "Insumo ou preparo", "Queijo aparece duas vezes. As quantidades foram somadas: 130 g."),
        ("Insumos", [6, 8, 9], "Insumo ou preparo", "Cebola aparece 3 vezes. As quantidades foram somadas: 2 kg."),
    ]


async def test_units_that_do_not_match(kitchen, preview):
    """Case 30: with an item, with a production of the file, and a unit nobody knows."""
    data = await preview(
        productions=[production(control_unit="litros")],
        dishes=[dish()],
        lines=[
            line("Molho", "Azeite", 1, "L"), line("Lasanha", "Queijo", 1, "L"), line("Lasanha", "Azeite", 1, "kg"),
            line("Lasanha", "Ovo", 1, "g"), line("Lasanha", "Molho", 1, "kg"), line("Lasanha", "Tomate", 1, "cx"),
        ],
        shelf_lives=[kept()],
    )

    assert data["productions"][0]["control_unit"] == "l"
    assert messages(data["dishes"][0]) == [
        "Queijo é medido em kg no Estoque. Use kg ou g.",
        "Azeite é medido em L no Estoque. Use L ou ml.",
        "Ovo é medido em un no Estoque. Use un.",
        "Molho é medido em L no Estoque. Use L ou ml.",
        "“cx” não é uma unidade aceita. Use kg, g, L, ml ou un.",
    ]


async def test_categories_in_singular_and_plural(kitchen, preview, make_recipe_category):
    """Case 31."""
    await make_recipe_category(name="Pratos Principais", groups=("dish",))
    await make_recipe_category(name="Porção", groups=("dish",))
    await make_recipe_category(name="Porçãos", groups=("dish",))

    data = await preview(
        dishes=[dish("Um", category="massa"), dish("Dois", category="Prato principal"), dish("Três", category="Porções")]
    )

    one, two, three = data["dishes"]
    assert (one["category"], two["category"]) == ("Massas", "Pratos Principais")
    assert three["category"] == "Porções"
    assert messages(three)[0].startswith("“Porções” não existe no grupo Pratos. Use “Porção”")


async def test_a_category_is_suggested_never_applied(kitchen, preview, make_recipe_category):
    """Case 32."""
    await make_recipe_category(name="Caldos & Molhos Frios", groups=("production",), is_active=False)
    await make_recipe_category(name="Bases, Molhos & Caldos", groups=("production",))

    data = await preview(productions=[production(category="Molhos")])

    [sauce] = data["productions"]
    assert sauce["category"] == "Molhos"
    assert messages(sauce)[0] == (
        "“Molhos” não existe no grupo Preparos. Use “Bases, Molhos & Caldos” ou cadastre a categoria."
    )


async def test_categories_that_do_not_serve(kitchen, preview, as_stockist, make_recipe_category):
    """Case 33: what to do depends on who may change the categories."""
    await make_recipe_category(name="Antigas", groups=("dish",), is_active=False)
    dishes = [dish("Um", category="Antigas"), dish("Dois", category="Bases"), dish("Três", category="Xis"), dish("Quatro", category="Massas Frescas")]

    admin = [messages(recipe)[0] for recipe in (await preview(dishes=dishes))["dishes"]]
    stockist = [messages(recipe)[0] for recipe in (await preview(dishes=dishes, headers=as_stockist))["dishes"]]

    assert admin == [
        "“Antigas” está inativa. Reative em Categorias de Ficha ou escolha outra.",
        "“Bases” não está no grupo Pratos. Escolha outra ou vincule a categoria em Categorias de Ficha.",
        "“Xis” não existe no grupo Pratos. Cadastre a categoria em Categorias de Ficha.",
        "“Massas Frescas” não existe no grupo Pratos. Use “Massas” ou cadastre a categoria.",
    ]
    assert stockist == [
        "“Antigas” está inativa. Peça a um administrador para reativar ou escolha outra.",
        "“Bases” não está no grupo Pratos. Escolha outra ou peça a um administrador para vincular a categoria.",
        "“Xis” não existe no grupo Pratos. Peça a um administrador para cadastrar a categoria.",
        "“Massas Frescas” não existe no grupo Pratos. Use “Massas” ou peça a um administrador para cadastrar a categoria.",
    ]


async def test_conservation(kitchen, preview, make_conservation_mode):
    """Cases 34 and 35."""
    await make_conservation_mode(name="Quente", default_hours=4, max_hours=None)
    await make_conservation_mode(name="Congelado", is_active=False)

    data = await preview(
        productions=[production("Certo"), production("Errado")],
        dishes=[dish()],
        lines=[line("Certo", "Tomate"), line("Errado", "Tomate"), line("Lasanha", "Queijo")],
        shelf_lives=[
            {"recipe": "Certo", "mode": "quente"},
            kept("Certo", "Refrigerado", 100, "h"),
            {"recipe": "Errado", "mode": "Refrigerado", "unit": "dias"},
            {"recipe": "Errado", "mode": "Refrigerado", "value": 2},
            kept("Errado", "Quente", 366),
            kept("Errado", "Congelado"),
            kept("Errado", "Geladeira"),
            kept("Errado", "Quente", 2, "semanas"),
            kept("Lasanha"),
        ],
    )

    good, bad = data["productions"]
    assert (good["status"], messages(good, "warnings")) == ("warning", ["Prazo vazio. Vale o padrão de Quente, 4 horas."])
    assert [(row["mode"], row["shelf_life"]["hours"], row["is_mode_default"]) for row in good["shelf_lives"]] == [
        ("Quente", 4, True), ("Refrigerado", 100, False),
    ]
    together = "Preencha o prazo e a unidade juntos, ou deixe os dois vazios."
    assert problems(bad) == [
        ("Conservação", [7], "Prazo", together),
        ("Conservação", [8], "Modo de conservação", "Este modo já está na linha 7."),
        ("Conservação", [8], "Horas ou dias", together),
        ("Conservação", [9], "Prazo", "Digite um valor de 1 a 365."),
        ("Conservação", [10], "Modo de conservação", "“Congelado” está inativo. Escolha outro modo ou reative este."),
        (
            "Conservação", [11], "Modo de conservação",
            "“Geladeira” não é um modo de conservação da sua empresa. Escolha um da lista.",
        ),
        ("Conservação", [12], "Modo de conservação", "Este modo já está na linha 9."),
        ("Conservação", [12], "Horas ou dias", "Use horas ou dias."),
    ]
    assert problems(data["dishes"][0]) == [("Conservação", [13], None, "Só preparo tem modo de conservação.")]


async def test_a_period_above_the_ceiling(kitchen, preview):
    """Case 34."""
    data = await preview(productions=[production()], lines=[line("Molho", "Tomate")], shelf_lives=[kept(value=6)])

    assert problems(data["productions"][0]) == [
        ("Conservação", [5], "Prazo", "Refrigerado aceita até 5 dias. A planilha tem 6 dias."),
    ]
    # The period was read: the preview shows it, as the frame 02
    assert [row["shelf_life"]["hours"] for row in data["productions"][0]["shelf_lives"]] == [144]


async def test_stock_limits(kitchen, preview):
    """Case 36."""
    limits = [{}, {"min_stock": 2}, {"max_stock": 9}, {"min_stock": 5, "max_stock": 5}, {"min_stock": 2, "max_stock": 9}]
    names = [f"Molho {index}" for index in range(5)]

    data = await preview(
        productions=[production(name, **fields) for name, fields in zip(names, limits, strict=True)],
        lines=[line(name, "Tomate") for name in names],
        shelf_lives=[kept(name) for name in names],
    )

    assert [(row["status"], row["min_stock"], row["max_stock"]) for row in data["productions"]] == [
        ("ready", None, None), ("ready", "2.000", None), ("ready", None, "9.000"), ("error", "5.000", "5.000"),
        ("ready", "2.000", "9.000"),
    ]
    assert problems(data["productions"][3]) == [
        ("Preparos", [8], "Estoque máximo", "O estoque máximo deve ser maior que o mínimo."),
    ]


async def test_registered_dishes_are_ignored(kitchen, preview, make_recipe):
    """Case 37: active or not, whatever is wrong with the row."""
    active = await make_recipe("Pizza", lines=[(kitchen["Queijo"], 100)])
    inactive = await make_recipe("Risoto", lines=[(kitchen["Queijo"], 100)], is_active=False)

    data = await preview(dishes=[dish("PIZZA", category=None), dish("Risoto")], lines=[line("Pizza", "Nada disso"), line("Risoto", "Queijo")])

    first, second = data["dishes"]
    assert (first["status"], first["errors"], first["warnings"], first["items_count"]) == ("existing", [], [], 1)
    assert first["existing"] == {"id": str(active.id), "is_active": True}
    assert second["existing"] == {"id": str(inactive.id), "is_active": False}
    assert data["missing_items"] == []


async def test_a_registered_production_is_used_by_the_dishes(kitchen, preview, make_recipe):
    """Case 38."""
    await make_recipe("Molho", recipe_type=RecipeType.SUB_RECIPE, with_shelf_life=False, lines=[(kitchen["Tomate"], 100)])

    data = await preview(
        productions=[production(yield_quantity="abc")],
        dishes=[dish()],
        lines=[line("Molho", "Tomate"), line("Lasanha", "Molho", 0.2)],
        shelf_lives=[kept()],
    )

    assert data["productions"][0]["status"] == "existing"
    [lasagna] = data["dishes"]
    assert (lasagna["status"], lasagna["uses"], lasagna["items"][0]["from_file"]) == ("ready", [], False)


async def test_an_inactive_registered_production(kitchen, preview, make_recipe, make_item):
    """§6.10: the message sends to the recipe, not to the stock."""
    item = await make_item(name="Molho", kind="semi_prepared", is_active=False)
    await make_recipe("Molho", recipe_type=RecipeType.SUB_RECIPE, with_shelf_life=False, item=item, is_active=False)

    data = await preview(dishes=[dish()], lines=[line("Lasanha", "Molho", 0.2)])

    assert messages(data["dishes"][0]) == ["“Molho” está inativo. Reative a ficha dele ou use outro insumo."]


async def test_names_already_taken(kitchen, preview, make_recipe):
    """Case 39."""
    await make_recipe("Pizza", lines=[(kitchen["Queijo"], 100)])
    await make_recipe("Pesto", recipe_type=RecipeType.SUB_RECIPE, with_shelf_life=False, lines=[(kitchen["Queijo"], 100)])

    data = await preview(productions=[production("tomate"), production("Pizza")], dishes=[dish("Pesto")])

    assert [problems(row)[0] for row in (*data["productions"], *data["dishes"])] == [
        ("Preparos", [5], "Nome do preparo", "Já existe um insumo com este nome no Estoque."),
        ("Preparos", [6], "Nome do preparo", "Já existe um prato com este nome."),
        ("Pratos", [5], "Nome do prato", "Já existe um preparo com este nome."),
    ]


async def test_a_name_repeated_in_the_file(kitchen, preview):
    """Case 40: between sheets and with another accent."""
    data = await preview(productions=[{}, production("Pão")], dishes=[dish("pao")], lines=[line("Pão", "Tomate")])

    own = "Cada ficha precisa de um nome só dela."
    assert messages(data["productions"][0])[0] == f"“Pão” se repete na linha 5 de Pratos. {own}"
    assert messages(data["dishes"][0])[0] == f"“pao” se repete na linha 6 de Preparos. {own}"
    # The line goes to the first one
    assert data["productions"][0]["items_count"] == 1
    assert "Lance ao menos 1 insumo na aba Insumos." in messages(data["dishes"][0])


async def test_a_production_in_error_blocks_who_uses_it(kitchen, preview):
    """Cases 41 and 42: C uses B, which uses A, which has errors."""
    data = await preview(
        productions=[production("Aa", yield_quantity=0), production("Bb")],
        dishes=[dish("Cc")],
        lines=[line("Aa", "Nada"), line("Bb", "Aa"), line("Cc", "Queijo"), line("Cc", "Bb")],
        shelf_lives=[kept("Aa"), kept("Bb")],
    )

    (first, second), [third] = data["productions"], data["dishes"]
    assert (first["status"], len(first["errors"])) == ("error", 2)
    assert (second["status"], second["errors"], second["blocked_by"]) == (
        "error", [], [{"id": 1, "name": "Aa", "line": 6, "error_count": 2}],
    )
    assert (third["status"], third["errors"], third["blocked_by"]) == (
        "error", [], [{"id": 2, "name": "Bb", "line": 8, "error_count": 0}],
    )


async def test_cycles(kitchen, preview):
    """Case 43."""
    names = ["Aa", "Bb", "Cc", "Dd", "Ee", "Ff"]
    data = await preview(
        productions=[production(name) for name in names],
        lines=[
            line("Aa", "Tomate"), line("Aa", "Bb"), line("Bb", "Aa"),
            line("Cc", "Dd"), line("Dd", "Ee"), line("Ee", "Cc"),
            line("Ff", "Ff"),
        ],
        shelf_lives=[kept(name) for name in names],
    )

    found = [problems(row) for row in data["productions"]]
    item = "Insumo ou preparo"
    assert found[0] == [("Insumos", [6, 7], item, "Aa usa Bb, que usa Aa. Tire um dos dois para fechar a conta.")]
    assert found[1] == [("Insumos", [6, 7], item, "Bb usa Aa, que usa Bb. Tire um dos dois para fechar a conta.")]
    assert found[2] == [
        ("Insumos", [8, 9, 10], item, "Cc usa Dd, que usa Ee, que usa Cc. Tire um deles para fechar a conta.")
    ]
    assert found[5] == [("Insumos", [11], item, "A ficha não pode usar ela mesma.")]
    assert {row["status"] for row in data["productions"]} == {"error"}


async def test_recipes_of_a_cycle_do_not_block_each_other(kitchen, preview):
    """Finding 14 of the verification: the cycle is one problem, told once. Who is out of it is blocked."""
    names = ["Aa", "Bb", "Cc", "Dd"]
    data = await preview(
        productions=[*(production(name) for name in names[:3]), production("Dd", yield_quantity=None)],
        dishes=[dish()],
        lines=[
            line("Aa", "Bb"), line("Bb", "Aa"), line("Bb", "Dd"),
            line("Cc", "Aa"), line("Dd", "Tomate"), line("Lasanha", "Cc"),
        ],
        shelf_lives=[kept(name) for name in names],
    )

    def blocks(row: dict) -> list[tuple[str, int]]:
        return [(block["name"], block["error_count"]) for block in row["blocked_by"]]

    first, second, third, _ = data["productions"]
    assert (blocks(first), len(first["errors"])) == ([], 1)
    assert (blocks(second), len(second["errors"])) == ([("Dd", 1)], 1)  # Dd has its own error
    assert blocks(third) == [("Aa", 1)]
    assert blocks(data["dishes"][0]) == [("Cc", 0)]
    assert {row["status"] for row in (*data["productions"], *data["dishes"])} == {"error"}


async def test_an_empty_markup_is_not_a_warning(kitchen, preview):
    """Finding 17 of the verification: the default is told in the detail, and the recipe is ready."""
    data = await preview(dishes=[dish(markup=None)], lines=[line("Lasanha", "Queijo")])

    lasagna = data["dishes"][0]
    assert (lasagna["status"], lasagna["warnings"]) == ("ready", [])
    assert (lasagna["markup"], lasagna["is_default_markup"]) == ("2.80", True)


async def test_depth(kitchen, preview, make_recipe):
    """Case 44: five levels pass, six don't, and the registered ones count."""
    def chain(size: int) -> dict:
        names = [f"Nível {index}" for index in range(1, size + 1)]
        return {
            "productions": [production(name) for name in names],
            "lines": [
                line(names[0], "Tomate"),
                *[line(name, below) for below, name in zip(names, names[1:])],
                line("Lasanha", names[-1]),
            ],
            "dishes": [dish()],
            "shelf_lives": [kept(name) for name in names],
        }

    five = await preview(**chain(5))
    assert {row["status"] for row in (*five["productions"], *five["dishes"])} == {"ready"}
    six = await preview(**chain(6))
    limit = "A composição passa do limite de 5 níveis de preparos."
    assert [row["status"] for row in six["productions"]] == ["ready"] * 5 + ["error"]
    assert problems(six["productions"][5]) == [("Insumos", [10], None, limit)]
    assert problems(six["dishes"][0]) == [("Insumos", [11], None, limit)]

    base = await make_recipe("Base", recipe_type=RecipeType.SUB_RECIPE, with_shelf_life=False, lines=[(kitchen["Tomate"], 10)])
    await make_recipe("Fundo", recipe_type=RecipeType.SUB_RECIPE, with_shelf_life=False, lines=[(item_ref(base), 10)])
    saved = chain(4)
    saved["lines"][0] = line("Nível 1", "Fundo")
    mixed = await preview(**saved)
    assert [row["status"] for row in mixed["productions"]] == ["ready"] * 3 + ["error"]
    assert messages(mixed["dishes"][0]) == [limit]


async def test_missing_costs_only_warn(kitchen, preview, make_item, make_recipe):
    """Case 45."""
    bread = await make_item(name="Pão italiano")
    await make_recipe("Torrada", recipe_type=RecipeType.SUB_RECIPE, with_shelf_life=False, lines=[(bread, 100)])

    data = await preview(
        productions=[production()],
        dishes=[dish()],
        lines=[line("Molho", "Pão italiano"), line("Lasanha", "Torrada"), line("Lasanha", "Molho")],
        shelf_lives=[kept()],
    )

    [sauce], [lasagna] = data["productions"], data["dishes"]
    assert (sauce["status"], lasagna["status"]) == ("warning", "warning")
    assert messages(sauce, "warnings") == ["Pão italiano não tem custo no Estoque. O custo do preparo fica incompleto."]
    # The one of the file has its own warning: it isn't repeated here (D5)
    assert problems(lasagna, "warnings") == [
        ("Insumos", [6], "Insumo ou preparo", "Torrada está com o custo incompleto. O custo do prato também fica."),
    ]


async def test_lines_of_no_recipe(kitchen, preview):
    """Case 46."""
    data = await preview(
        dishes=[dish()],
        lines=[line("Lasanha", "Queijo"), line("Lazanha", "Tomate"), {"item": "Tomate"}],
        shelf_lives=[kept("Molhu")],
        steps=[{"recipe": "Lazanha", "text": "Asse."}],
    )

    assert data["dishes"][0]["status"] == "ready"
    end = "Esta linha não entra em nenhuma ficha."
    assert [(row["sheet"], row["lines"], row["field"], row["message"]) for row in data["unassigned"]] == [
        ("Insumos", [6], "Ficha", f"“Lazanha” não está nas abas Preparos nem Pratos. {end}"),
        ("Insumos", [7], "Ficha", "Escolha a ficha desta linha."),
        ("Conservação", [5], "Preparo", f"“Molhu” não está na aba Preparos. {end}"),
        ("Modo de preparo", [5], "Ficha", f"“Lazanha” não está nas abas Preparos nem Pratos. {end}"),
    ]


async def test_nothing_of_another_company_matters(
    kitchen, preview, company_b, make_item, make_category, make_recipe_category, make_conservation_mode, make_recipe
):
    """Case 47."""
    file = workbook(
        productions=[production()],
        dishes=[dish()],
        lines=[line("Molho", "Funghi"), line("Lasanha", "Queijo")],
        shelf_lives=[kept(mode="Congelado")],
    )
    before = await preview(file)
    funghi = await make_item(company_b, await make_category(company_b, name="Secos B"), name="Funghi")
    await make_recipe_category(company_b, name="Massas")
    await make_conservation_mode(company_b, name="Congelado")
    await make_recipe("Lasanha", company=company_b, lines=[(funghi, 10)])

    assert await preview(file) == before
    assert before["dishes"][0]["status"] == "ready"


async def test_the_cook_and_the_fingerprint(client, as_cook, kitchen, preview, db_session):
    """Case 48."""
    data = workbook(dishes=[dish()], lines=[line("Lasanha", "Tomate")])
    assert (await _post(client, as_cook, data)).status_code == 403

    first = await preview(data)
    assert (await preview(data))["file_hash"] == first["file_hash"]
    kitchen["Tomate"].correction_factor = D("1.50")
    await db_session.flush()
    assert (await preview(data))["file_hash"] != first["file_hash"]


async def test_the_number_of_queries_does_not_grow(client, as_admin, kitchen, preview, make_recipe, db_session):
    """Case 49."""
    await make_recipe("Pesto", recipe_type=RecipeType.SUB_RECIPE, with_shelf_life=False, lines=[(kitchen["Queijo"], 100)])

    def file(size: int) -> bytes:
        half = range(size // 2)
        return workbook(
            productions=[production(f"Molho {index}") for index in half],
            dishes=[dish(f"Prato {index}") for index in half],
            lines=[
                entry
                for index in half
                for entry in (
                    line(f"Molho {index}", "Tomate"), line(f"Molho {index}", "Pesto"),
                    line(f"Prato {index}", f"Molho {index}"), line(f"Prato {index}", "Queijo"),
                )
            ],
            shelf_lives=[kept(f"Molho {index}") for index in half],
        )

    counts = []
    for size in (10, 200):
        with count_queries(db_session) as statements:
            result = await preview(file(size))
        assert {row["status"] for row in (*result["productions"], *result["dishes"])} == {"ready"}
        counts.append(len(statements))
    assert counts[0] == counts[1] <= 30


async def test_long_texts_and_too_many_rows(kitchen, preview):
    """§6.8 and §6.10: limits of texts, steps and ingredients."""
    data = await preview(
        productions=[production(description="x" * 1001)],
        dishes=[dish("P" * 121), dish(serving_container="e" * 81)],
        lines=[line("Molho", "Tomate"), line("Lasanha", "Queijo", 0.001, "un", net=None)],
        shelf_lives=[kept()],
        steps=[{"recipe": "Molho", "text": f"Passo {index}"} for index in range(52)] + [{"recipe": "Lasanha", "text": "y" * 2001}],
    )

    assert problems(data["productions"][0]) == [
        ("Preparos", [5], "Descrição", "Use até 1.000 letras."),
        ("Modo de preparo", [55, 56], None, "A ficha aceita até 50 passos."),
    ]
    assert messages(data["dishes"][0])[0] == "Use até 120 letras."
    assert messages(data["dishes"][1])[0] == "Use até 80 letras."
    assert messages(data["dishes"][1])[-1] == "Use até 2.000 letras."


async def test_a_quantity_that_vanishes_when_divided(kitchen, preview):
    """§6.4."""
    data = await preview(dishes=[dish(batch_dishes=9)], lines=[line("Lasanha", "Ovo", 0.001, "un")])

    assert problems(data["dishes"][0]) == [
        ("Insumos", [5], "Quantidade bruta", "Dividida por 9, a quantidade fica zerada."),
    ]
