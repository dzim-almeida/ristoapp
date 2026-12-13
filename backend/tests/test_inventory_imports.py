"""Import preview: no writes, tenant category lookup and duplicate handling."""

import uuid
from decimal import Decimal
from io import BytesIO
from types import SimpleNamespace
from unittest.mock import AsyncMock
from zipfile import ZipFile

import pytest
from openpyxl import Workbook

from src.core.errors import ConflictError
from src.modules.inventory.normalization import normalize_name
from src.modules.inventory.services import imports


class _Result:
    def __init__(self, values):
        self.values = values

    def all(self):
        return self.values


class _Session:
    def __init__(self, categories, items):
        self.responses = iter((_Result(categories), _Result(items)))
        self.queries = []

    async def scalars(self, statement):
        self.queries.append(statement)
        return next(self.responses)


@pytest.mark.anyio
async def test_preview_detects_duplicate_invalid_and_valid_rows():
    company_id = uuid.uuid4()
    category = SimpleNamespace(id=uuid.uuid4(), normalized_name=normalize_name("Secos"), name="Secos", is_active=True)
    existing = SimpleNamespace(normalized_name=normalize_name("Farinha"), normalized_sku="far-001")
    session = _Session([category], [existing])
    data = (
        "Nome;SKU;Categoria;Unidade;Estoque mínimo;Estoque máximo;Saldo inicial;Custo inicial total\n"
        "Farinha;FAR-001;Secos;kg;1;20;5;35,00\n"
        "Açúcar;ACU-001;Secos;kg;1;20;5;35,00\n"
        "Sal;SAL-001;Secos;kg;1;20;4;-1\n"
    ).encode()
    result = await imports.preview(session, SimpleNamespace(company_id=company_id), "itens.csv", data, {})
    assert [row["status"] for row in result["rows"]] == ["duplicate", "valid", "invalid"]
    assert set(result["payloads"]) == {3}
    assert result["payloads"][3].initial_cost.total_value == 35
    assert all(company_id in query.compile().params.values() for query in session.queries)


@pytest.mark.anyio
async def test_preview_rejects_missing_required_mapping_and_never_selects_rows():
    result = await imports.preview(_Session([], []), SimpleNamespace(company_id=uuid.uuid4()), "itens.csv", b"Produto;Unidade\nSal;kg\n", {})
    assert "name" in result["missing"]
    assert result["rows"] == []


def test_template_has_bom_and_csv_header():
    assert imports.template().decode("utf-8-sig").startswith("Nome;SKU;Categoria;")


@pytest.mark.anyio
async def test_xlsx_uses_first_sheet_and_validates_unit_and_balance():
    workbook = Workbook()
    sheet = workbook.active
    sheet.append(["Nome", "Categoria", "Unidade", "Estoque mínimo", "Estoque máximo", "Saldo inicial", "Custo inicial total"])
    sheet.append(["Tomate", "Hortifrúti", "kg", 1, 20, 0, None])
    output = BytesIO()
    workbook.save(output)
    category = SimpleNamespace(id=uuid.uuid4(), normalized_name="hortifruti", name="Hortifrúti", is_active=True)
    result = await imports.preview(_Session([category], []), SimpleNamespace(company_id=uuid.uuid4()), "itens.xlsx", output.getvalue(), {})
    assert result["rows"][0]["status"] == "valid"
    assert result["payloads"][2].initial_cost is None


@pytest.mark.anyio
async def test_confirmation_requires_the_same_file_and_mapping():
    company_id = uuid.uuid4()
    category = SimpleNamespace(id=uuid.uuid4(), normalized_name="secos", name="Secos", is_active=True)
    row = b"Nome;Categoria;Unidade;Estoque minimo;Estoque maximo;Saldo inicial\nSal;Secos;kg;1;20;0\n"
    mapping = {"min_stock": "Estoque minimo", "max_stock": "Estoque maximo"}
    initial = await imports.preview(_Session([category], []), SimpleNamespace(company_id=company_id), "itens.csv", row, mapping)
    with pytest.raises(ConflictError) as raised:
        await imports.confirm(
            _Session([category], []), SimpleNamespace(company_id=company_id), "itens.csv", row,
            {**mapping, "min_stock": "Estoque maximo", "max_stock": "Estoque minimo"},
            initial["file_hash"], [2],
        )
    assert raised.value.code == "IMPORT_CHANGED"


@pytest.mark.anyio
async def test_confirmation_returns_success_after_commit_and_logs_count(monkeypatch, caplog):
    company_id = uuid.uuid4()
    ctx = SimpleNamespace(company_id=company_id, user_id=uuid.uuid4())
    category = SimpleNamespace(id=uuid.uuid4(), normalized_name="secos", name="Secos", is_active=True)
    data = (
        "Nome;Categoria;Unidade;Estoque mínimo;Estoque máximo;Saldo inicial\n"
        "Sal de teste;Secos;kg;1;20;0\n"
    ).encode()
    initial = await imports.preview(_Session([category], []), ctx, "itens.csv", data, {})
    session = _Session([category], [])
    session.commit = AsyncMock()
    session.rollback = AsyncMock()
    stage = AsyncMock()
    monkeypatch.setattr(imports.items, "stage_item", stage)

    with caplog.at_level("INFO", logger=imports.logger.name):
        result = await imports.confirm(session, ctx, "itens.csv", data, initial["mapping"], initial["file_hash"], [2])

    assert result == {"created": 1}
    stage.assert_awaited_once()
    session.commit.assert_awaited_once()
    session.rollback.assert_not_awaited()
    assert any(record.created_count == 1 for record in caplog.records if record.name == imports.logger.name)

@pytest.mark.anyio
@pytest.mark.parametrize(
    ("limits_header", "limits_value", "expected"),
    [("", "", (None, None)), (";Estoque máximo", ";12", (None, 12)), (";Estoque mínimo;Estoque máximo", ";;", (None, None))],
)
async def test_preview_accepts_missing_stock_limits(limits_header, limits_value, expected):
    category = SimpleNamespace(id=uuid.uuid4(), normalized_name="secos", name="Secos", is_active=True)
    data = f"Nome;Categoria;Unidade;Saldo inicial{limits_header}\nSal;Secos;kg;0{limits_value}\n".encode()
    result = await imports.preview(
        _Session([category], []), SimpleNamespace(company_id=uuid.uuid4()), "itens.csv", data, {},
    )
    assert result.get("missing", []) == []
    assert result["rows"][0]["status"] == "valid"
    payload = result["payloads"][2]
    assert (payload.min_stock, payload.max_stock) == expected

@pytest.mark.anyio
async def test_preview_resolves_active_category_equivalents_or_suggests_category_actions():
    from src.modules.auth.public import CompanyRole

    active = SimpleNamespace(id=uuid.uuid4(), normalized_name="carnes", name="Carnes", is_active=True)
    inactive = SimpleNamespace(id=uuid.uuid4(), normalized_name="secos", name="Secos", is_active=False)
    ctx = SimpleNamespace(company_id=uuid.uuid4(), role=CompanyRole.ADMIN)
    data = (
        "Nome;Categoria;Unidade;Saldo inicial\n"
        "Patinho;CARNES;kg;0\n"
        "Acém;Carne;kg;0\n"
        "Aveia;Seco;kg;0\n"
        "Sal;Temperos;kg;0\n"
        "Feijão;;kg;0\n"
    ).encode()
    result = await imports.preview(_Session([active, inactive], []), ctx, "itens.csv", data, {})
    exact, singular, disabled, unknown, empty = result["rows"]
    assert exact["values"]["category"] == singular["values"]["category"] == "Carnes"
    assert singular["original_category"] == "Carne"
    assert {payload.category_id for payload in result["payloads"].values()} == {active.id}
    assert len(result["payloads"]) == 2
    assert (disabled["status"], disabled["category_action"]) == ("invalid", "reactivate")
    assert (unknown["status"], unknown["category_action"]) == ("invalid", "create")
    assert unknown["can_manage_category"]
    assert "category_action" not in empty

    ctx.role = CompanyRole.STOCKIST
    result = await imports.preview(_Session([active, inactive], []), ctx, "itens.csv", data, {})
    assert not result["rows"][3]["can_manage_category"]
    assert result["rows"][3]["errors"][0].startswith("Peça a um administrador.")

@pytest.mark.anyio
async def test_preview_reports_actual_validation_fields_for_invalid_rows():
    category = SimpleNamespace(id=uuid.uuid4(), normalized_name="secos", name="Secos", is_active=True)
    data = (
        "Nome;Categoria;Unidade;Estoque mínimo;Estoque máximo;Saldo inicial\n"
        f"{'Azeite ' * 20}premium;Secos;l;;;0\n"
        "Açúcar;Secos;un;0;0;0\n"
        "Aveia;Secos;pacote;0;5;0\n"
        "Arroz;Secos;kg;0;abc;0\n"
        "Sal;Secos;kg;5;1;0\n"
        "Farinha;Secos;kg;0;1;0\n"
    ).encode()
    result = await imports.preview(
        _Session([category], []), SimpleNamespace(company_id=uuid.uuid4()), "itens.csv", data, {},
    )
    assert [row["status"] for row in result["rows"]] == ["invalid"] * 5 + ["valid"]
    assert [row["errors"] for row in result["rows"]] == [
        ["Nome: Use no máximo 120 caracteres."],
        ["Estoque máximo: Informe um valor maior que 0."],
        ["Unidade: Use kg, g, l, ml ou un."],
        ["Estoque máximo: informe um número válido."],
        ["Estoque máximo: O estoque máximo deve ser maior que o mínimo."],
        [],
    ]
    assert set(result["payloads"]) == {7}

@pytest.mark.anyio
async def test_preview_blocks_fractional_counts_but_accepts_fractional_weight_and_volume():
    category = SimpleNamespace(id=uuid.uuid4(), normalized_name="secos", name="Secos", is_active=True)
    data = (
        "Nome;Categoria;Unidade;Estoque mínimo;Estoque máximo;Saldo inicial;Custo inicial total\n"
        "Ovos;Secos;un;;;1,5;6\n"
        "Copos;Secos;un;1,5;10;0;\n"
        "Pratos;Secos;un;1;10,5;0;\n"
        "Caixas;Secos;un;0;10,0;2,0;6\n"
        "Farinha;Secos;kg;1,5;10,5;1,5;6\n"
        "Óleo;Secos;l;1,5;10,5;1,5;6\n"
    ).encode()
    result = await imports.preview(
        _Session([category], []), SimpleNamespace(company_id=uuid.uuid4()), "itens.csv", data, {},
    )
    assert [row["status"] for row in result["rows"]] == ["invalid"] * 3 + ["valid"] * 3
    for row, field in zip(result["rows"][:3], ("Saldo inicial", "Estoque mínimo", "Estoque máximo"), strict=True):
        assert row["errors"] == [f"{field}: Informe uma quantidade inteira para a unidade un."]
    assert set(result["payloads"]) == {5, 6, 7}

@pytest.mark.anyio
async def test_xlsx_normalizes_numeric_noise_but_rejects_real_subcent_costs():
    book = Workbook()
    sheet = book.active
    sheet.append(["Nome", "Categoria", "Unidade", "Saldo inicial", "Custo inicial total"])
    sheet.append(["Provolone", "Secos", "KG", 7.713, 462.78])
    sheet["E2"].number_format = '"R$" #,##0.00'
    sheet.append(["Parmesão", "Secos", "kg", 1, 462.781])
    sheet.append(["Mussarela", "Secos", "kg", 1, "462.78000000000003"])
    original = BytesIO()
    book.save(original)
    file = BytesIO()
    with ZipFile(original) as source, ZipFile(file, "w") as target:
        for entry in source.infolist():
            content = source.read(entry)
            if entry.filename == "xl/worksheets/sheet1.xml":
                assert b">462.78<" in content
                content = content.replace(b">462.78<", b">462.78000000000003<", 1)
            target.writestr(entry, content)

    category = SimpleNamespace(id=uuid.uuid4(), normalized_name="secos", name="Secos", is_active=True)
    result = await imports.preview(
        _Session([category], []), SimpleNamespace(company_id=uuid.uuid4()), "itens.xlsx", file.getvalue(), {},
    )
    assert [row["status"] for row in result["rows"]] == ["valid", "invalid", "invalid"]
    assert result["rows"][0]["values"]["initial_cost"] == "462.78"
    assert result["payloads"][2].initial_cost.total_value == Decimal("462.78")
    assert result["payloads"][2].initial_stock.quantity == Decimal("7.713")
    assert all(row["errors"] == ["Custo inicial total: Use no máximo 2 casas decimais."] for row in result["rows"][1:])

@pytest.mark.anyio
async def test_confirmation_refuses_when_category_resolves_to_a_different_record(monkeypatch):
    from src.modules.auth.public import CompanyRole

    ctx = SimpleNamespace(company_id=uuid.uuid4(), user_id=uuid.uuid4(), role=CompanyRole.ADMIN)
    fallback = SimpleNamespace(id=uuid.uuid4(), normalized_name="carnes", name="Carnes", is_active=True)
    exact = SimpleNamespace(id=uuid.uuid4(), normalized_name="carne", name="Carne", is_active=True)
    data = b"Nome;Categoria;Unidade;Saldo inicial\nPatinho;Carne;kg;0\n"
    shown = await imports.preview(_Session([fallback], []), ctx, "itens.csv", data, {})
    assert shown["payloads"][2].category_id == fallback.id
    stage = AsyncMock()
    monkeypatch.setattr(imports.items, "stage_item", stage)
    session = _Session([fallback, exact], [])
    session.commit = AsyncMock()
    with pytest.raises(ConflictError) as raised:
        await imports.confirm(session, ctx, "itens.csv", data, shown["mapping"], shown["file_hash"], [2])
    assert raised.value.code == "IMPORT_CHANGED"
    stage.assert_not_awaited()
    session.commit.assert_not_awaited()


@pytest.mark.anyio
async def test_cp1252_csv_supports_custom_headers_and_decimal_comma():
    category = SimpleNamespace(id=uuid.uuid4(), normalized_name="secos", name="Secos", is_active=True)
    data = "Produto;Família;Medida;Quantidade disponível;Custo\nAçúcar;Secos;KG;1,25;8,50\n".encode("cp1252")
    mapping = {"name": "Produto", "category": "Família", "unit": "Medida",
               "initial_stock": "Quantidade disponível", "initial_cost": "Custo"}
    result = await imports.preview(
        _Session([category], []), SimpleNamespace(company_id=uuid.uuid4()), "itens.csv", data, mapping,
    )
    [row] = result["rows"]
    assert row["status"] == "valid"
    assert row["values"]["name"] == "Açúcar"
    assert result["payloads"][2].initial_stock.quantity == Decimal("1.25")
    assert result["payloads"][2].initial_cost.total_value == Decimal("8.50")

@pytest.mark.anyio
async def test_confirmation_rolls_back_when_a_later_item_cannot_be_created(monkeypatch):
    category = SimpleNamespace(id=uuid.uuid4(), normalized_name="secos", name="Secos", is_active=True)
    ctx = SimpleNamespace(company_id=uuid.uuid4(), user_id=uuid.uuid4())
    data = b"Nome;Categoria;Unidade;Saldo inicial\nSal;Secos;kg;0\nFarinha;Secos;kg;0\n"
    result = await imports.preview(_Session([category], []), ctx, "itens.csv", data, {})
    session = _Session([category], [])
    session.commit = AsyncMock()
    session.rollback = AsyncMock()
    stage = AsyncMock(side_effect=[None, ConflictError(message="Conflito após a primeira gravação.")])
    monkeypatch.setattr(imports.items, "stage_item", stage)
    with pytest.raises(ConflictError):
        await imports.confirm(session, ctx, "itens.csv", data, result["mapping"], result["file_hash"], [2, 3])
    assert stage.await_count == 2
    session.commit.assert_not_awaited()
    session.rollback.assert_awaited_once()

@pytest.mark.anyio
@pytest.mark.parametrize("header", ["Fator de Correção", "FC da cozinha"])
async def test_preview_and_confirm_use_the_supplied_correction_factor(header, monkeypatch):
    category = SimpleNamespace(id=uuid.uuid4(), normalized_name="secos", name="Secos", is_active=True)
    ctx = SimpleNamespace(company_id=uuid.uuid4(), user_id=uuid.uuid4())
    data = (
        f"Nome;Categoria;Unidade;Saldo inicial;{header}\n"
        "Farinha;Secos;kg;0;1,25\n"
        "Sal;Secos;kg;0;\n"
        "Aveia;Secos;kg;0;0,9\n"
    ).encode()
    mapping = {} if header == "Fator de Correção" else {"correction_factor": header}
    shown = await imports.preview(_Session([category], []), ctx, "itens.csv", data, mapping)
    assert [row["status"] for row in shown["rows"]] == ["valid", "valid", "invalid"]
    assert shown["rows"][1]["values"]["correction_factor"] == "1.00"
    assert "Fator de Correção" in shown["rows"][2]["errors"][0]

    stage = AsyncMock()
    monkeypatch.setattr(imports.items, "stage_item", stage)
    session = _Session([category], [])
    session.commit = AsyncMock()
    assert await imports.confirm(
        session, ctx, "itens.csv", data, shown["mapping"], shown["file_hash"], [2, 3],
    ) == {"created": 2}
    assert [call.args[2].correction_factor for call in stage.await_args_list] == [Decimal("1.25"), Decimal("1.00")]


@pytest.mark.anyio
async def test_preview_accepts_zero_or_missing_cost_with_initial_stock():
    category = SimpleNamespace(id=uuid.uuid4(), normalized_name="secos", name="Secos", is_active=True)
    data = (
        "Nome;Categoria;Unidade;Saldo inicial;Custo inicial total\n"
        "Arroz;Secos;kg;2;\n"
        "Feijao;Secos;kg;3;0\n"
        "Sal;Secos;kg;0;0\n"
        "Fuba;Secos;kg;1;-1\n"
    ).encode()
    result = await imports.preview(
        _Session([category], []), SimpleNamespace(company_id=uuid.uuid4()), "itens.csv", data, {},
    )
    assert [row["status"] for row in result["rows"]] == ["valid", "valid", "valid", "invalid"]
    assert result["payloads"][2].initial_cost.total_value == 0
    assert result["payloads"][3].initial_cost.total_value == 0
    assert result["payloads"][4].initial_cost is None
