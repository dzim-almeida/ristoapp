import csv
import io
import json

import pytest
from httpx import ASGITransport, AsyncClient
from openpyxl import load_workbook

from src.core.errors import ConflictError
from src.main import app
from src.modules.recipes.services.imports import template

URL = "/api/v1/recipes/recipes/import"


@pytest.mark.anyio
@pytest.mark.parametrize("extension", ["xlsx", "csv"])
async def test_recipe_import_maps_columns_and_commits_only_selected_valid_dishes(
    committed_recipes_company, monkeypatch, extension,
):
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
        item = await stage_item(session, ctx, CreateItemRequest.model_validate({
            "name": "Farinha de trigo", "category_id": company["category"].id, "unit": "kg",
            "min_stock": "1", "max_stock": "10", "initial_stock": {"quantity": "0", "unit": "kg"},
        }))
        item_id = str(item.id)
        await session.commit()

    book = load_workbook(io.BytesIO(template()))
    first = book.active
    first["B1"] = "EXEMPLO DE PRATO"
    first["A12"] = "Matéria-prima"
    first["B2"] = "—" if extension == "csv" else None
    first["B5"] = "-" if extension == "csv" else None
    first["B6"] = "R$ —" if extension == "csv" else None
    first["B10"] = "–" if extension == "csv" else None
    first["A13"] = "Farinha de trig"
    first["C13"] = "GR."
    first.insert_rows(14)
    for column, value in enumerate(["Farinha de trigo", None, "Quilograma", 0.2, 0.18], 1):
        first.cell(14, column, value)
    second = book.copy_worksheet(first)
    second["B1"] = "Prato com insumo ausente"
    second["A13"] = "Insumo inexistente"
    third = book.copy_worksheet(first)
    third["B1"] = "Outra ficha válida"
    duplicate = book.copy_worksheet(first)
    duplicate["B1"] = "eXeMpLo de PrAtO"
    for block in (second, third, duplicate):
        for row in block.values:
            first.append(row)
    if extension == "csv":
        csv_output = io.StringIO(newline="")
        writer = csv.writer(csv_output, delimiter=";")
        writer.writerows(first.values)
        data = csv_output.getvalue().encode("utf-8-sig")
    else:
        second["B1"] = "Ficha ignorada da segunda aba"
        book.active = second
        output = io.BytesIO()
        book.save(output)
        data = output.getvalue()
    upload = {"file": (f"fichas.{extension}", data)}
    headers = company["admin"]
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        unmapped = await client.post(f"{URL}/preview", headers=headers, files=upload)
        assert unmapped.json()["data"]["missing"] == ["ingredient"]
        mapped = await client.post(f"{URL}/preview", headers=headers, files=upload,
                                   data={"mapping": json.dumps({"ingredient": "Matéria-prima"})})
        assert mapped.status_code == 200, mapped.text
        suggestion = mapped.json()["data"]["rows"][0]["ingredient_review"][0]
        assert suggestion["selected"] is None
        assert suggestion["options"][0] == {"id": item_id, "name": "Farinha de trigo"}
        links = json.dumps({suggestion["key"]: item_id})
        mapped = await client.post(f"{URL}/preview", headers=headers, files=upload,
                                   data={"mapping": json.dumps({"ingredient": "Matéria-prima"}), "associations": links})
        assert mapped.status_code == 200, mapped.text
        review = mapped.json()["data"]
        assert review["rows"][0]["ingredient_review"][0]["selected"]["id"] == item_id
        assert [row["status"] for row in review["rows"]] == ["valid", "invalid", "valid", "duplicate"]
        assert review["rows"][0]["name"] == "Exemplo de prato"
        assert review["rows"][0]["items"] == 1
        assert review["rows"][0]["portions"] == "1"
        assert review["rows"][0]["price"] == ""
        assert "consolidadas" in review["rows"][0]["warnings"][0]
        form = {"mapping": json.dumps(review["mapping"]), "file_hash": review["file_hash"], "ids": "[1, 2]", "associations": links}
        rejected = await client.post(f"{URL}/confirm", headers=headers, files=upload, data=form)
        assert rejected.status_code == 409
        from src.modules.recipes.services import recipes as recipe_service

        stage = recipe_service.stage_recipe

        async def fail_after_first(session, ctx, payload):
            if payload.name == "Outra ficha válida":
                raise ConflictError(message="Conflito durante a confirmação.")
            return await stage(session, ctx, payload)

        with monkeypatch.context() as patch:
            patch.setattr(recipe_service, "stage_recipe", fail_after_first)
            failed_batch = await client.post(f"{URL}/confirm", headers=headers, files=upload, data={**form, "ids": "[1, 3]"})
            assert failed_batch.status_code == 409
        after_failure = await client.get("/api/v1/recipes/recipes", headers=headers)
        assert after_failure.json()["data"] == []
        saved = await client.post(f"{URL}/confirm", headers=headers, files=upload, data={**form, "ids": "[1]"})
        assert saved.status_code == 200, saved.text
        assert saved.json()["data"]["created"] == 1
        result = await client.get("/api/v1/recipes/recipes", headers=headers)
        assert [row["name"] for row in result.json()["data"]] == ["Exemplo de prato"]
        record = result.json()["data"][0]
        assert record["menu_price"] is None
        detail = await client.get(f"/api/v1/recipes/recipes/{record['id']}", headers=headers)
        assert detail.status_code == 200, detail.text
        assert detail.json()["data"]["portions"] == 1
        assert detail.json()["data"]["prep_time_minutes"] is None
        summary = await client.get("/api/v1/recipes/recipes/summary", headers=headers)
        assert summary.json()["data"]["average_cmv_percent"] is None

def test_empty_template_blocks_do_not_extend_previous_recipe():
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
    first.append(["Ficha técnica:", "Segundo prato"])
    first.append(["Item Insumo", "Unidade", "Quantidade Bruta"])
    first.append(["Tomate", "g", 50])
    output = io.BytesIO()
    book.save(output)

    _, rows = read_rows(output.getvalue(), ".xlsx", FileErrors())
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

    from decimal import Decimal

    category = SimpleNamespace(id=uuid.uuid4(), name="SOBREMESAS DA CASA", normalized_name="sobremesas da casa")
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
    template_rows = book.active.max_row
    for idx, name in enumerate(["SOBREMESAS DA CASA", "sObReMeSaS da CASA", "Festivos", "DOCES REGIONAIS"]):
        sheet = book.active if idx == 0 else book.copy_worksheet(book.active)
        sheet["B1"] = f"Ficha {idx}"
        sheet["B3"] = name
        sheet["A6"] = "Preço de venda ideal:"
        sheet["C6"] = "Preço de venda: R$ -"
        if idx > 0:
            for row in sheet.iter_rows(max_row=template_rows, values_only=True):
                book.worksheets[0].append(row)
    output = io.BytesIO()
    book.save(output)
    ctx = SimpleNamespace(company_id=uuid.uuid4(), role=CompanyRole.ADMIN)

    result, payloads = await imports.preview(None, ctx, "fichas.xlsx", output.getvalue(), {})
    exact, singular, unknown, disabled = result["rows"]
    assert [exact["category"], singular["category"]] == ["Sobremesas da casa", "Sobremesas da casa"]
    assert [payload.category_id for payload in payloads.values()] == [category.id, category.id]
    assert exact["warnings"] == singular["warnings"] == []
    assert [payload.menu_price for payload in payloads.values()] == [Decimal("19.9")] * 2
    assert (unknown["status"], unknown["category_action"]) == ("invalid", "create")
    assert (disabled["status"], disabled["category_action"]) == ("invalid", "reactivate")
    assert unknown["can_manage_category"]

    ctx.role = CompanyRole.STOCKIST
    result, _ = await imports.preview(None, ctx, "fichas.xlsx", output.getvalue(), {})
    assert not result["rows"][2]["can_manage_category"]
    assert result["rows"][2]["errors"][0].startswith("Peça a um administrador.")

@pytest.mark.anyio
async def test_preview_matches_known_header_variants_between_blocks_and_rejects_ambiguous_columns(monkeypatch):
    import uuid
    from types import SimpleNamespace
    from unittest.mock import AsyncMock

    from src.modules.auth.public import CompanyRole
    from src.modules.inventory import public as inventory
    from src.modules.recipes.services import imports

    category = SimpleNamespace(id=uuid.uuid4(), name="Entrada", normalized_name="entrada")
    item = SimpleNamespace(id=uuid.uuid4(), name="Farinha de trigo", base_unit=inventory.BaseUnit("g"))
    monkeypatch.setattr(imports.repository, "list_active_categories", AsyncMock(return_value=[category]))
    monkeypatch.setattr(imports.repository, "find_recipe_by_normalized_name", AsyncMock(return_value=None))
    monkeypatch.setattr(imports, "_find_item", AsyncMock(return_value=item))
    monkeypatch.setattr(imports, "validate_lines", AsyncMock(return_value=[]))
    monkeypatch.setattr(imports, "check_depth", AsyncMock())

    book = load_workbook(io.BytesIO(template()))
    alternate = book.copy_worksheet(book.active)
    alternate["B1"] = "Prato com outros cabeçalhos"
    for cell, value in {"A12": "Ingrediente", "C12": "Unidade", "D12": "Peso bruto", "E12": "Peso líquido"}.items():
        alternate[cell] = value
    ambiguous = book.copy_worksheet(alternate)
    ambiguous["B1"] = "Prato com cabeçalho repetido"
    ambiguous["B12"] = "INGREDIENTE"
    for block in (alternate, ambiguous):
        for row in block.values:
            book.active.append(row)
    output = io.BytesIO()
    book.save(output)
    ctx = SimpleNamespace(company_id=uuid.uuid4(), role=CompanyRole.ADMIN)
    result, payloads = await imports.preview(None, ctx, "fichas.xlsx", output.getvalue(), {})
    assert [row["status"] for row in result["rows"]] == ["valid", "valid", "invalid"]
    assert "mais de uma coluna" in result["rows"][2]["errors"][0]
    assert set(payloads) == {1, 2}
    confirmed, _ = await imports.preview(None, ctx, "fichas.xlsx", output.getvalue(), result["mapping"])
    assert confirmed["file_hash"] == result["file_hash"]

    replacement = SimpleNamespace(id=uuid.uuid4(), name=item.name, base_unit=item.base_unit)
    monkeypatch.setattr(imports, "_find_item", AsyncMock(return_value=replacement))
    monkeypatch.setattr(imports.repository, "lock_company_recipes", AsyncMock())
    stage = AsyncMock()
    monkeypatch.setattr(imports.recipes, "stage_recipe", stage)
    with pytest.raises(ConflictError):
        await imports.confirm(None, ctx, "fichas.xlsx", output.getvalue(), result["mapping"], result["file_hash"], [1])
    stage.assert_not_awaited()
