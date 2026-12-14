"""Import preview: no writes, tenant group and category lookup and duplicate handling."""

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


GROUP = SimpleNamespace(id=uuid.uuid4(), normalized_name="mercearia", name="Mercearia")


class _Session:
    """The four reads of the preview: groups, categories, links (execute) and items. By default one
    "Mercearia" group with every category linked (Inventory 47)."""

    def __init__(self, categories, items, groups=None, links=None):
        groups = [GROUP] if groups is None else groups
        links = [(GROUP.id, category.id) for category in categories] if links is None else links
        self.responses = iter((_Result(groups), _Result(categories), _Result(items)))
        self.links = _Result(links)
        self.queries = []

    async def scalars(self, statement):
        self.queries.append(statement)
        return next(self.responses)

    async def execute(self, statement):
        self.queries.append(statement)
        return self.links


def grouped(text: str, group: str = "Mercearia", before: str = "Categoria") -> str:
    """The same sheet with a "Grupo" column before `before` (Inventory 47: the group is required)."""
    lines = text.split("\n")
    index = lines[0].split(";").index(before)
    out = []
    for number, line in enumerate(lines):
        if not line:
            out.append(line)
            continue
        cells = line.split(";")
        cells.insert(index, "Grupo" if number == 0 else group)
        out.append(";".join(cells))
    return "\n".join(out)


@pytest.mark.anyio
async def test_preview_detects_duplicate_invalid_and_valid_rows():
    company_id = uuid.uuid4()
    category = SimpleNamespace(id=uuid.uuid4(), normalized_name=normalize_name("Secos"), name="Secos", is_active=True)
    existing = SimpleNamespace(normalized_name=normalize_name("Farinha"), normalized_sku="far-001")
    session = _Session([category], [existing])
    data = grouped(
        "Nome;SKU;Categoria;Unidade;Estoque mínimo;Estoque máximo;Saldo inicial;Custo inicial total\n"
        "Farinha;FAR-001;Secos;kg;1;20;5;35,00\n"
        "Açúcar;ACU-001;Secos;kg;1;20;5;35,00\n"
        "Sal;SAL-001;Secos;kg;1;20;4;\n"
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
    """Inventory 47 · case 38."""
    assert imports.template().decode("utf-8-sig").startswith("Nome;SKU;Grupo;Categoria;")


@pytest.mark.anyio
async def test_xlsx_uses_first_sheet_and_validates_unit_and_balance():
    workbook = Workbook()
    sheet = workbook.active
    sheet.append(["Nome", "Grupo", "Categoria", "Unidade", "Estoque mínimo", "Estoque máximo", "Saldo inicial", "Custo inicial total"])
    sheet.append(["Tomate", "Mercearia", "Hortifrúti", "kg", 1, 20, 0, None])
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
    row = grouped("Nome;Categoria;Unidade;Estoque minimo;Estoque maximo;Saldo inicial\nSal;Secos;kg;1;20;0\n").encode()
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
    data = grouped(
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
    data = grouped(f"Nome;Categoria;Unidade;Saldo inicial{limits_header}\nSal;Secos;kg;0{limits_value}\n").encode()
    result = await imports.preview(
        _Session([category], []), SimpleNamespace(company_id=uuid.uuid4()), "itens.csv", data, {},
    )
    assert result.get("missing", []) == []
    assert result["rows"][0]["status"] == "valid"
    payload = result["payloads"][2]
    assert (payload.min_stock, payload.max_stock) == expected

def _category(name: str, *, active: bool = True) -> SimpleNamespace:
    return SimpleNamespace(id=uuid.uuid4(), normalized_name=normalize_name(name), name=name, is_active=active)


def _group(name: str) -> SimpleNamespace:
    return SimpleNamespace(id=uuid.uuid4(), normalized_name=normalize_name(name), name=name)


@pytest.mark.anyio
async def test_sheet_without_the_group_column_misses_it():
    """Inventory 47 · case 39."""
    data = b"Nome;Categoria;Unidade;Saldo inicial\nSal;Secos;kg;0\n"
    result = await imports.preview(_Session([], []), SimpleNamespace(company_id=uuid.uuid4()), "itens.csv", data, {})
    assert result["missing"] == ["group"]


@pytest.mark.anyio
async def test_row_without_category_and_group_equivalents():
    """Inventory 47 · cases 40 and 41."""
    from src.modules.auth.public import CompanyRole

    hortifruti, carnes = _group("Hortifrúti"), _group("Carnes")
    ctx = SimpleNamespace(company_id=uuid.uuid4(), role=CompanyRole.ADMIN)
    data = "Nome;Grupo;Categoria;Unidade;Saldo inicial\nAlface;Hortifruti;;un;0\nPatinho;Carne;;kg;0\n".encode()
    result = await imports.preview(_Session([], [], groups=[hortifruti, carnes], links=[]), ctx, "itens.csv", data, {})
    first, second = result["rows"]
    assert (first["status"], second["status"]) == ("valid", "valid")
    assert (first["values"]["group"], first["original_group"]) == ("Hortifrúti", "Hortifruti")
    assert (second["values"]["group"], second["original_group"]) == ("Carnes", "Carne")
    assert [(p.group_id, p.category_id) for p in result["payloads"].values()] == [(hortifruti.id, None), (carnes.id, None)]


@pytest.mark.anyio
@pytest.mark.parametrize(("role", "prefix"), [("admin", ""), ("stockist", "Peça a um administrador. ")])
async def test_rows_blocked_by_group_or_category(role, prefix):
    """Inventory 47 · cases 42, 43, 44 and 47."""
    from src.modules.auth.public import CompanyRole

    hortifruti, outro = _group("Hortifrúti"), _group("Outro")
    folhas, frutas = _category("Folhas"), _category("Frutas", active=False)
    ctx = SimpleNamespace(company_id=uuid.uuid4(), role=CompanyRole(role))
    data = (
        "Nome;Grupo;Categoria;Unidade;Saldo inicial\n"
        "Sem grupo;;Folhas;un;0\n"
        "Grupo novo;Hortifruti Orgânico;;un;0\n"
        "Categoria nova;Hortifrúti;Legumes;un;0\n"
        "Fora do grupo;Hortifrúti;Folhas;un;0\n"
        "Inativa;Hortifrúti;Frutas;un;0\n"
    ).encode()
    session = _Session([folhas, frutas], [], groups=[hortifruti, outro], links=[(outro.id, folhas.id), (hortifruti.id, frutas.id)])
    result = await imports.preview(session, ctx, "itens.csv", data, {})
    assert [row["status"] for row in result["rows"]] == ["invalid"] * 5
    assert [row["errors"] for row in result["rows"]] == [
        ["Informe o grupo do insumo na planilha."],
        [f"{prefix}Cadastre o grupo «Hortifruti Orgânico» em Grupos para importar este insumo."],
        [f"{prefix}Cadastre a categoria «Legumes» no grupo «Hortifrúti» em Grupos para importar este insumo."],
        [f"{prefix}Vincule a categoria «Folhas» ao grupo «Hortifrúti» em Grupos para importar este insumo."],
        [f"{prefix}Reative a categoria «Frutas» em Grupos para importar este insumo."],
    ]
    assert result["payloads"] == {}
    for row in result["rows"]:
        assert "category_action" not in row and "can_manage_category" not in row


@pytest.mark.anyio
async def test_category_linked_to_another_group_and_to_the_rows_group():
    """Inventory 47 · case 45."""
    hortifruti, outro = _group("Hortifrúti"), _group("Outro")
    folhas = _category("Folhas")
    data = "Nome;Grupo;Categoria;Unidade;Saldo inicial\nAlface;Hortifrúti;folha;un;0\n".encode()
    session = _Session([folhas], [], groups=[hortifruti, outro], links=[(outro.id, folhas.id), (hortifruti.id, folhas.id)])
    result = await imports.preview(session, SimpleNamespace(company_id=uuid.uuid4()), "itens.csv", data, {})
    [row] = result["rows"]
    assert (row["status"], row["values"]["category"], row["original_category"]) == ("valid", "Folhas", "folha")
    assert (result["payloads"][2].group_id, result["payloads"][2].category_id) == (hortifruti.id, folhas.id)

@pytest.mark.anyio
async def test_preview_reports_actual_validation_fields_for_invalid_rows():
    category = SimpleNamespace(id=uuid.uuid4(), normalized_name="secos", name="Secos", is_active=True)
    data = grouped(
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
    data = grouped(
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
    sheet.append(["Nome", "Grupo", "Categoria", "Unidade", "Saldo inicial", "Custo inicial total"])
    sheet.append(["Provolone", "Mercearia", "Secos", "KG", 7.713, 462.78])
    sheet["F2"].number_format = '"R$" #,##0.00'
    sheet.append(["Parmesão", "Mercearia", "Secos", "kg", 1, 462.781])
    sheet.append(["Mussarela", "Mercearia", "Secos", "kg", 1, "462.78000000000003"])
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
    data = grouped("Nome;Categoria;Unidade;Saldo inicial\nPatinho;Carne;kg;0\n").encode()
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
    data = grouped(
        "Produto;Família;Medida;Quantidade disponível;Custo\nAçúcar;Secos;KG;1,25;8,50\n", before="Família"
    ).replace("Grupo;", "Setor;", 1).encode("cp1252")
    mapping = {"name": "Produto", "group": "Setor", "category": "Família", "unit": "Medida",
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
    data = grouped("Nome;Categoria;Unidade;Saldo inicial\nSal;Secos;kg;0\nFarinha;Secos;kg;0\n").encode()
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
    data = grouped(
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
