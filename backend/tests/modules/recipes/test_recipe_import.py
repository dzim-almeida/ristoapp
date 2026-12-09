import io
import json

import pytest
from httpx import ASGITransport, AsyncClient
from openpyxl import load_workbook

from src.main import app
from src.modules.recipes.services.imports import template

URL = "/api/v1/recipes/recipes/import"


@pytest.mark.anyio
async def test_recipe_import_maps_columns_and_commits_only_selected_valid_dishes(committed_recipes_company):
    from src.modules.auth.database.model import CompanyRole
    from src.modules.auth.dependencies import SecurityContext
    from src.modules.inventory.schemas.items import CreateItemRequest
    from src.modules.inventory.services.items import stage_item
    from src.modules.recipes.database.model import RecipeCategory

    company = committed_recipes_company
    ctx = SecurityContext(company["admin_id"], company["company"].id, CompanyRole.ADMIN, "Admin")
    async with company["factory"]() as session:
        session.add(RecipeCategory(company_id=ctx.company_id, created_by=ctx.user_id,
                                   name="Entrada", normalized_name="entrada", is_active=True))
        await stage_item(session, ctx, CreateItemRequest.model_validate({
            "name": "Farinha de trigo", "category_id": company["category"].id, "unit": "kg",
            "min_stock": "1", "max_stock": "10", "initial_stock": {"quantity": "0", "unit": "kg"},
        }))
        await session.commit()

    book = load_workbook(io.BytesIO(template()))
    first = book.active
    first["A12"] = "Matéria-prima"
    first.insert_rows(14)
    for column, value in enumerate(["Farinha de trigo", None, "kg", 0.2, 0.18], 1):
        first.cell(14, column, value)
    second = book.copy_worksheet(first)
    second["B1"] = "Prato com insumo ausente"
    second["A13"] = "Insumo inexistente"
    output = io.BytesIO()
    book.save(output)
    upload = {"file": ("fichas.xlsx", output.getvalue())}
    headers = company["admin"]
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        unmapped = await client.post(f"{URL}/preview", headers=headers, files=upload)
        assert unmapped.json()["data"]["missing"] == ["ingredient"]
        mapped = await client.post(f"{URL}/preview", headers=headers, files=upload,
                                   data={"mapping": json.dumps({"ingredient": "Matéria-prima"})})
        assert mapped.status_code == 200, mapped.text
        review = mapped.json()["data"]
        assert [row["status"] for row in review["rows"]] == ["valid", "invalid"]
        assert review["rows"][0]["items"] == 1
        assert "consolidadas" in review["rows"][0]["warnings"][0]
        form = {"mapping": json.dumps(review["mapping"]), "file_hash": review["file_hash"], "ids": "[1, 2]"}
        rejected = await client.post(f"{URL}/confirm", headers=headers, files=upload, data=form)
        assert rejected.status_code == 409
        saved = await client.post(f"{URL}/confirm", headers=headers, files=upload, data={**form, "ids": "[1]"})
        assert saved.status_code == 200, saved.text
        assert saved.json()["data"]["created"] == 1
        result = await client.get("/api/v1/recipes/recipes", headers=headers)
        assert [row["name"] for row in result.json()["data"]] == ["Exemplo de prato"]

def test_empty_templates_and_titleless_sheets_do_not_extend_previous_recipe():
    from src.core.tabular import read_rows
    from src.modules.recipes.services.imports import FileErrors, _blocks

    book = load_workbook(io.BytesIO(template()))
    first = book.active
    first.append(["Ficha técnica:"])
    first.append(["Rendimento:", 99])
    first.append(["Modo de preparo:", "Texto de uma ficha vazia."])
    empty = book.create_sheet("Aba sem título de ficha")
    empty.append(["Rendimento:", 101])
    empty.append(["Item Insumo", "Unidade", "Quantidade Bruta"])
    empty.append(["Sal", "g", 300])
    next_sheet = book.create_sheet("Segunda ficha")
    next_sheet.append(["Ficha técnica:", "Segundo prato"])
    next_sheet.append(["Item Insumo", "Unidade", "Quantidade Bruta"])
    next_sheet.append(["Tomate", "g", 50])
    output = io.BytesIO()
    book.save(output)

    _, rows = read_rows(output.getvalue(), ".xlsx", FileErrors(), all_sheets=True)
    first_block, second_block = _blocks(rows, {})
    assert first_block[0]["portions"] == "4"
    assert first_block[0]["steps"] == "Misture os ingredientes."
    assert first_block[2][0][0] == "Farinha de trigo"
    assert second_block[0]["name"] == "Segundo prato"
    assert second_block[2][0][0] == "Tomate"

def test_original_template_footer_ends_ingredients_and_keeps_preparation():
    from src.modules.recipes.services.imports import _blocks, _integer

    [(metadata, _, ingredients)] = _blocks([
        ["Ficha técnica: Croqueta"],
        ["Rendimento: 14 porções"],
        ["Item Insumo", "Marca", "Unidade de Medida", "Quantidade Bruta"],
        ["Alho", None, "g", 30],
        ["Utensílios necessários.", None, None, "Equipamentos necessários"],
        ["Faca", None, None, "Forno"],
        ["Modo de preparo", None, None, "Tempo de preparo", 25],
        ["Misture os ingredientes."],
    ], {})
    assert _integer(metadata["portions"], "rendimento") == 14
    assert [row[0] for row in ingredients] == ["Alho"]
    assert metadata["steps"] == "Misture os ingredientes."
    assert metadata["time"] == "25"

@pytest.mark.anyio
async def test_missing_net_and_factor_default_to_gross_without_warning(monkeypatch):
    import uuid
    from decimal import Decimal
    from types import SimpleNamespace
    from unittest.mock import AsyncMock

    from src.modules.inventory import public as inventory
    from src.modules.recipes.services import imports

    item = SimpleNamespace(id=uuid.uuid4(), base_unit=inventory.BaseUnit("g"))
    monkeypatch.setattr(imports, "_find_item", AsyncMock(return_value=item))
    warnings = []
    payload = await imports._payload(
        None, None,
        {"name": "Tostada", "category": "Entradas", "portions": "4", "markup": "2", "price": "20"},
        ["Insumo", "Unidade", "Bruto", "Líquido", "FC"],
        [["Farinha", "g", "100", "0", ""]],
        {"ingredient": "Insumo", "unit": "Unidade", "gross": "Bruto", "net": "Líquido", "factor": "FC"},
        {"entradas": SimpleNamespace(id=uuid.uuid4())}, {}, warnings,
    )
    assert payload.items[0].gross_quantity == payload.items[0].net_quantity == Decimal("100")
    assert warnings == []

@pytest.mark.anyio
async def test_preview_resolves_active_categories_or_suggests_creation_and_reactivation(monkeypatch):
    import uuid
    from types import SimpleNamespace
    from unittest.mock import AsyncMock

    from src.modules.auth.public import CompanyRole
    from src.modules.inventory import public as inventory
    from src.modules.recipes.services import imports

    category = SimpleNamespace(id=uuid.uuid4(), name="Sobremesas", normalized_name="sobremesas")
    inactive = SimpleNamespace(name="Doces Regionais")
    item = SimpleNamespace(id=uuid.uuid4(), name="Farinha de trigo", base_unit=inventory.BaseUnit("g"))
    monkeypatch.setattr(imports.repository, "list_active_categories", AsyncMock(return_value=[category]))
    monkeypatch.setattr(imports.repository, "find_recipe_by_normalized_name", AsyncMock(return_value=None))
    monkeypatch.setattr(imports.repository, "find_category_by_normalized_name", AsyncMock(
        side_effect=lambda *_, normalized_name, **__: inactive if normalized_name == "doces regionais" else None
    ))
    monkeypatch.setattr(imports, "_find_item", AsyncMock(return_value=item))
    monkeypatch.setattr(imports, "validate_lines", AsyncMock(return_value=[]))
    monkeypatch.setattr(imports, "check_depth", AsyncMock())
    book = load_workbook(io.BytesIO(template()))
    for idx, name in enumerate(["SOBREMESAS", "SOBREMESA", "Festivos", "DOCES REGIONAIS"]):
        sheet = book.active if idx == 0 else book.copy_worksheet(book.active)
        sheet["B1"] = f"Ficha {idx}"
        sheet["B3"] = name
    output = io.BytesIO()
    book.save(output)
    ctx = SimpleNamespace(company_id=uuid.uuid4(), role=CompanyRole.ADMIN)

    result, payloads = await imports.preview(None, ctx, "fichas.xlsx", output.getvalue(), {})
    exact, singular, unknown, disabled = result["rows"]
    assert [exact["category"], singular["category"]] == ["Sobremesas", "Sobremesas"]
    assert [payload.category_id for payload in payloads.values()] == [category.id, category.id]
    assert "associada a «Sobremesas»" in singular["warnings"][0]
    assert (unknown["status"], unknown["category_action"]) == ("invalid", "create")
    assert (disabled["status"], disabled["category_action"]) == ("invalid", "reactivate")
    assert unknown["can_manage_category"]

    ctx.role = CompanyRole.STOCKIST
    result, _ = await imports.preview(None, ctx, "fichas.xlsx", output.getvalue(), {})
    assert not result["rows"][2]["can_manage_category"]
    assert result["rows"][2]["errors"][0].startswith("Peça a um administrador.")
