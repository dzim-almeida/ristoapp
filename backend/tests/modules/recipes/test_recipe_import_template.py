"""GET /api/v1/recipes/recipes/import/template (Tech-spec 25)."""

import io
import re

import pytest
from openpyxl import Workbook, load_workbook

from src.modules.recipes.services import import_layout as layout
from src.modules.recipes.services.import_template import TemplateLists, build_template

from tests.modules.recipes.conftest import RECIPES_URL

pytestmark = pytest.mark.anyio

URL = f"{RECIPES_URL}/import/template"
EMPTY = TemplateLists(items=[], dish_categories=[], production_categories=[], modes=[])


def _book(data: bytes) -> Workbook:
    return load_workbook(io.BytesIO(data))


async def _download(client, headers) -> Workbook:
    response = await client.get(URL, headers=headers)
    assert response.status_code == 200, response.text
    return _book(response.content)


def _column(book: Workbook, letter: str) -> list[object]:
    sheet = book["Listas"]
    return [sheet[f"{letter}{row}"].value for row in range(5, sheet.max_row + 1) if sheet[f"{letter}{row}"].value]


async def test_admin_and_stockist_download(client, as_admin, as_stockist, as_cook):
    """Tech-spec 25 · case 01."""
    for headers in (as_admin, as_stockist):
        response = await client.get(URL, headers=headers)
        assert response.status_code == 200
        assert response.headers["content-type"] == "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        assert response.headers["content-disposition"] == 'attachment; filename="modelo-fichas-tecnicas.xlsx"'
    assert (await client.get(URL, headers=as_cook)).status_code == 403
    assert (await client.get(URL)).status_code == 401


async def test_sheets_and_metadata():
    """Case 02."""
    book = _book(build_template(EMPTY))

    assert book.sheetnames == [
        "Comece aqui", "Preparos", "Pratos", "Insumos", "Conservação", "Modo de preparo", "Listas", "_ristoapp",
    ]
    meta = book["_ristoapp"]
    assert meta.sheet_state == "veryHidden"
    assert [tuple(cell.value for cell in row) for row in meta["A1:B4"]] == [
        ("template", "ristoapp-recipes"), ("version", 2), ("header_row", 4), ("first_row", 5),
    ]
    assert book.calculation.fullCalcOnLoad is True


async def test_keys_titles_and_look_of_each_sheet():
    """Case 03."""
    book = _book(build_template(EMPTY))
    fills = {"required": "FFDC2626", "optional": "FF475569", "auto": "FFE2E8F0"}

    for sheet in layout.SHEETS:
        page = book[sheet.title]
        assert page.row_dimensions[3].hidden is True
        assert [cell.value for cell in page[3]] == [column.key for column in sheet.columns]
        assert [cell.value for cell in page[4]] == [
            f"{column.title} *" if column.kind == "required" else column.title for column in sheet.columns
        ]
        assert [cell.fill.fgColor.rgb for cell in page[4]] == [fills[column.kind] for column in sheet.columns]
        assert (page["A1"].value, page["A2"].value) == (sheet.title, sheet.intro)
        assert page.freeze_panes == "B5"
        assert {cell.font.name for cell in page[4]} == {"Arial"}
        for column, cell in zip(sheet.columns, page[4], strict=True):
            assert page.column_dimensions[cell.column_letter].width == column.width
        assert page.protection.sheet is False
    tabs = {title: book[title].sheet_properties.tabColor.rgb[-6:] for title in book.sheetnames[:-1]}
    assert tabs == {
        "Comece aqui": "0F172A", "Preparos": "DC2626", "Pratos": "DC2626", "Insumos": "DC2626",
        "Conservação": "DC2626", "Modo de preparo": "CBD5E1", "Listas": "CBD5E1",
    }
    assert book["Comece aqui"].protection.sheet and book["Listas"].protection.sheet
    assert not book["Listas"].protection.password
    assert book["Listas"].column_dimensions["K"].hidden and book["Listas"].column_dimensions["L"].hidden


async def test_lists_bring_the_active_items(client, as_admin, make_item):
    """Case 04: common and produced, with the unit; an inactive one stays out."""
    await make_item(name="Tomate")
    await make_item(name="Azeite", base_unit="ml", unit="l")
    await make_item(name="Molho Pronto", kind="semi_prepared")
    await make_item(name="Cebola", is_active=False)

    book = await _download(client, as_admin)

    assert list(zip(_column(book, "A"), _column(book, "B"), strict=True)) == [
        ("Azeite", "L"), ("Molho Pronto", "kg"), ("Tomate", "kg"),
    ]
    assert _column(book, "E") == ["kg", "g", "L", "ml", "un"]


async def test_categories_of_each_group(client, as_admin, make_recipe_category):
    """Case 05."""
    await make_recipe_category(name="Pratos Principais", groups=("dish",))
    await make_recipe_category(name="Massas")
    await make_recipe_category(name="Molhos", groups=("production",))
    await make_recipe_category(name="Antiga", is_active=False)
    await make_recipe_category(name="Solta", groups=())

    book = await _download(client, as_admin)

    assert _column(book, "C") == ["Massas", "Pratos Principais"]
    assert _column(book, "D") == ["Massas", "Molhos"]


async def test_modes_with_periods(client, as_admin, make_conservation_mode):
    """Case 06."""
    await make_conservation_mode()
    await make_conservation_mode(name="Quente", temperature_range="acima de 60 °C", default_hours=4, max_hours=None)
    await make_conservation_mode(name="Congelado", is_active=False)

    book = await _download(client, as_admin)

    assert [tuple(cell.value for cell in row) for row in book["Listas"]["F5:I6"]] == [
        ("Quente", "acima de 60 °C", "4 horas", "Sem limite"),
        ("Refrigerado", "até 4 °C", "3 dias", "5 dias"),
    ]


async def test_nothing_of_another_company(
    client, as_admin, company_b, make_item, make_category, make_recipe_category, make_conservation_mode
):
    """Case 07."""
    await make_item(company_b, await make_category(company_b, name="Secos B"), name="Segredo")
    await make_recipe_category(company_b, name="Segredo")
    await make_conservation_mode(company_b, name="Segredo")

    book = await _download(client, as_admin)

    assert not [cell.value for page in book for row in page.iter_rows() for cell in row if "Segredo" in str(cell.value)]


async def test_company_text_is_never_a_formula(client, as_admin, make_item):
    """Case 08."""
    for name in ("=1+1", "#N/A"):
        await make_item(name=name)

    page = (await _download(client, as_admin))["Listas"]

    assert {(page[cell].value, page[cell].data_type) for cell in ("A5", "A6")} == {("=1+1", "s"), ("#N/A", "s")}


async def test_a_company_without_registrations():
    """Case 09: every range has at least one line."""
    book = _book(build_template(EMPTY))

    names = {name: defined.attr_text for name, defined in book.defined_names.items()}
    assert names["categorias_pratos"] == "Listas!$C$5:$C$5"
    assert names["categorias_producao"] == "Listas!$D$5:$D$5"
    assert names["modos"] == "Listas!$F$5:$F$5"
    assert names["unidades"] == "Listas!$E$5:$E$9"
    assert "Listas!$L$5:$L$204" in names["insumos"]
    assert "Listas!$A$5:$A$5" in book["Preparos"]["L5"].value


async def test_ranges_follow_the_size_of_the_lists():
    """Case 10: 30 items end at line 34."""
    items = [(f"Insumo {index:02}", "kg") for index in range(30)]
    book = _book(build_template(TemplateLists(items, ["Pratos"], ["Molhos"], [("Frio", "4 °C", "3 dias", "5 dias")])))

    assert "Listas!$A$5:$A$34" in book["Preparos"]["L204"].value
    assert "Listas!$A$5:$A$34" in book["Insumos"]["H2004"].value
    assert "Listas!$B$5:$B$34" in book["Insumos"]["G5"].value
    assert "Listas!$H$5:$H$5" in book["Conservação"]["E604"].value
    assert "Listas!$L$5:$L$234" in book.defined_names["insumos"].attr_text
    assert book["Listas"]["L34"].value == "=A34"
    assert "ROW()-4-30" in book["Listas"]["L35"].value and book["Listas"]["L234"].value and not book["Listas"]["L235"].value
    assert book["Listas"]["K404"].value and not book["Listas"]["K405"].value
    # Relative references follow the line
    assert re.search(r"TRIM\(A204\)", book["Preparos"]["L204"].value)


async def test_validations():
    """Case 11: the lists that only warn are the recipe, the item and the production."""
    book = _book(build_template(EMPTY))

    for sheet in layout.SHEETS:
        rules = {str(rule.sqref): rule for rule in book[sheet.title].data_validations.dataValidation}
        assert len(rules) == sum(column.kind != "auto" for column in sheet.columns)
        for index, column in enumerate(sheet.columns):
            if column.kind == "auto":
                continue
            letter = chr(ord("A") + index)
            rule = rules[f"{letter}5:{letter}{sheet.last_row}"]
            assert (rule.errorStyle or "stop") == ("warning" if column.options_warn_only else "stop"), column.key
            assert (rule.promptTitle, rule.prompt, rule.errorTitle, rule.error) == (
                column.title, column.hint, "Confira este campo", column.hint,
            )
            assert rule.showInputMessage and rule.showErrorMessage
    lines = {str(rule.sqref): rule for rule in book["Insumos"].data_validations.dataValidation}
    gross = lines["D5:D2004"]
    assert (gross.type, gross.operator, gross.formula1, gross.formula2) == ("decimal", "between", "0.001", "999999.999")
    assert (lines["B5:B2004"].type, lines["B5:B2004"].formula1) == ("list", "insumos")
    products = {str(rule.sqref): rule for rule in book["Preparos"].data_validations.dataValidation}
    assert (products["C5:C204"].type, products["C5:C204"].formula1) == ("list", '"kg,L,un"')
    assert (products["E5:E204"].type, products["A5:A204"].type) == ("whole", "textLength")


async def test_quantities_have_the_general_format():
    """Finding 15 of the verification: "0.###" shows 8 as "8," in Excel."""
    book = _book(build_template(EMPTY))
    expected = {None: "General", 0: "0", 2: "#,##0.00", 3: "General"}

    for sheet in layout.SHEETS:
        for index, column in enumerate(sheet.columns, 1):
            if column.kind != "auto":
                for row in (5, sheet.last_row):
                    assert book[sheet.title].cell(row, index).number_format == expected[column.places], column.key


async def test_the_check_of_a_recipe_that_uses_itself_is_only_for_productions():
    """Finding 4 of the verification: a dish sold as it comes has the name of its item."""
    formula = _book(build_template(EMPTY))["Insumos"]["H7"].value

    assert "IF(AND(A7=B7,COUNTIF('Preparos'!$A$5:$A$204,B7)>0),\"A ficha não pode usar ela mesma\"" in formula
    assert "IF(A7=B7," not in formula
    assert formula.count("(") == formula.count(")")


async def test_no_old_name_is_left():
    """ADR-005: the workbook speaks of preparos, insumos and preço de venda, also in the formulas and hints."""
    book = _book(build_template(EMPTY))
    texts = {cell.value for page in book for row in page.iter_rows() for cell in row if isinstance(cell.value, str)}
    texts |= set(book.sheetnames) | {name.attr_text for name in book.defined_names.values()}
    for page in book:
        for rule in page.data_validations.dataValidation:
            texts |= {rule.promptTitle, rule.prompt, rule.errorTitle, rule.error}

    assert [text for text in texts if text and re.search("produç|ingrediente|cardápio|receita", text, re.IGNORECASE)] == []


async def test_the_template_comes_empty():
    """Case 12."""
    book = _book(build_template(EMPTY))

    for sheet in layout.SHEETS:
        page = book[sheet.title]
        for row in page.iter_rows(min_row=5):
            for column, cell in zip(sheet.columns, row, strict=True):
                assert (cell.value is None) == (column.kind != "auto"), cell.coordinate
        assert page.max_row == sheet.last_row
