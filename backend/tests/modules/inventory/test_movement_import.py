import io
import json

import pytest
from httpx import ASGITransport, AsyncClient
from openpyxl import Workbook

from src.main import app
from src.modules.auth.public import CompanyRole, SecurityContext
from src.modules.inventory.schemas.items import CreateItemRequest
from src.modules.inventory.services.items import stage_item

PREFIX = "/api/v1/inventory/movements/import"


@pytest.mark.anyio
@pytest.mark.parametrize("extension", ["csv", "xlsx"])
async def test_review_and_confirm_only_entries_outputs_and_losses(committed_company, extension):
    company = committed_company
    ctx = SecurityContext(company["admin_id"], company["company"].id, CompanyRole.ADMIN, "Admin")
    async with company["factory"]() as session:
        item = await stage_item(session, ctx, CreateItemRequest.model_validate({
            "name": "Farinha", "sku": "FAR-001", "group_id": str(company["group"].id), "category_id": company["category"].id, "unit": "kg",
            "min_stock": "0", "max_stock": "20", "initial_stock": {"quantity": "0", "unit": "kg"},
        }))
        item_id = item.id
        await session.commit()
    rows = [
        ("Categoria movimento", "Insumo", "Unidade", "Quantidade", "Custo total", "Motivo"),
        ("Entrada", "FAR-001", "KG", "5", "20,00", ""),
        ("SAIDA", "Farinha", "kg", "2", "", "Produção"),
        ("Perda", "Farinha", "kg", "1", "", "Quebra"),
        ("Ajuste", "Farinha", "kg", "1", "", "Inventário"),
        ("Saída", "Farinha", "kg", "10", "", "Produção"),
        ("Entrada", "", "kg", "1", "10", ""),
    ]
    if extension == "csv":
        data = "\n".join(";".join(row) for row in rows).encode()
    else:
        book = Workbook()
        for row in rows:
            book.active.append(row)
        other = book.create_sheet()
        other.append(rows[0])
        other.append(rows[1])
        output = io.BytesIO()
        book.save(output)
        data = output.getvalue()
    file = {"file": (f"movimentacoes.{extension}", data)}
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        headers = company["admin"]
        assert (await client.post(f"{PREFIX}/preview", headers=company["cook"], files=file)).status_code == 403
        missing = await client.post(f"{PREFIX}/preview", headers=headers, files=file)
        assert missing.json()["data"]["missing"] == ["type"]
        response = await client.post(f"{PREFIX}/preview", headers=headers, files=file,
                                     data={"mapping": json.dumps({"type": "Categoria movimento"})})
        assert response.status_code == 200, response.text
        result = response.json()["data"]
        assert [row["status"] for row in result["rows"]] == ["valid", "valid", "valid", "invalid", "invalid", "invalid"]
        item_url = f"/api/v1/inventory/items/{item_id}"
        assert (await client.get(item_url, headers=headers)).json()["data"]["stock"] == "0.000"
        form = {"mapping": json.dumps(result["mapping"]), "file_hash": result["file_hash"]}
        refused = await client.post(f"{PREFIX}/confirm", headers=headers, files=file, data={**form, "lines": "[2,6]"})
        assert refused.status_code == 422, refused.text
        assert (await client.get(item_url, headers=headers)).json()["data"]["stock"] == "0.000"
        saved = await client.post(f"{PREFIX}/confirm", headers=headers, files=file, data={**form, "lines": "[4,3,2]"})
        assert saved.status_code == 200, saved.text
        assert saved.json()["data"] == {"created": 3}
        assert (await client.get(item_url, headers=headers)).json()["data"]["stock"] == "2.000"
        repeat = await client.post(f"{PREFIX}/confirm", headers=headers, files=file, data={**form, "lines": "[2,3,4]"})
        assert repeat.status_code == 409
        reviewed = await client.post(f"{PREFIX}/preview", headers=headers, files=file, data={"mapping": form["mapping"]})
        assert [row["status"] for row in reviewed.json()["data"]["rows"]][:3] == ["duplicate"] * 3


@pytest.mark.anyio
@pytest.mark.parametrize("extension", ["csv", "xlsx"])
async def test_cmv_purchase_report_without_type_or_unit(monkeypatch, extension):
    import uuid
    from types import SimpleNamespace
    from unittest.mock import AsyncMock

    from src.modules.inventory.services import movement_imports as service

    item = SimpleNamespace(id=uuid.uuid4(), is_active=True, unit="kg")
    monkeypatch.setattr(service.repository, "find_item_by_normalized_name", AsyncMock(return_value=item))
    monkeypatch.setattr(service.repository, "get_movement", AsyncMock(return_value=None))
    rows = [
        ("SEMANA 1 (01 A 06)", "", ""),
        ("Insumo", "Qtd. comprada", "Compra (R$)"),
        ("Provolone", "0,000", "0,00"),
        ("Parmesão", "23,900", "R$ 1.912,00"),
        ("SEMANA 2 (07 A 13)", "", ""),
        ("Insumo", "Qtd. comprada", "Compra (R$)"),
        ("Parmesão", "3,000", "20,00"),
        ("Provolone", "0,000", "10,00"),
    ]
    if extension == "csv":
        data = "\n".join(";".join(row) for row in rows).encode("cp1252")
    else:
        book = Workbook()
        for row in rows:
            book.active.append(row)
        output = io.BytesIO()
        book.save(output)
        data = output.getvalue()
    ctx = SimpleNamespace(company_id=uuid.uuid4())
    result, payloads = await service._prepare(None, ctx, f"compras.{extension}", data, {})
    assert result["purchase_report"] and not result["missing"]
    assert [row["status"] for row in result["rows"]] == ["valid", "valid", "invalid"]
    assert [row["values"]["unit"] for row in result["rows"]] == ["kg"] * 3
    assert [payload.notes for _, payload in payloads.values()] == ["SEMANA 1 (01 A 06)", "SEMANA 2 (07 A 13)"]
    assert [payload.cost.total_value for _, payload in payloads.values()] == [1912, 20]
    replay, _ = await service._prepare(None, ctx, f"compras.{extension}", data, result["mapping"])
    assert replay["file_hash"] == result["file_hash"]
