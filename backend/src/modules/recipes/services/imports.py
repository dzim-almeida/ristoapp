"""Preview and atomically import the repeated spreadsheet blocks of the recipe template."""

import hashlib
import io
import json
import re
import uuid
from difflib import SequenceMatcher
from decimal import Decimal, InvalidOperation

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from pydantic import ValidationError
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.errors import AppError, BadRequestError, ConflictError
from src.core.tabular import read_rows
from src.modules.auth.public import CompanyRole, SecurityContext
from src.modules.inventory import public as inventory
from src.modules.recipes.database import repository
from src.modules.recipes.schemas.recipes import ImportFinalDishRequest, RecipeType
from src.modules.recipes.services import recipes
from src.modules.recipes.services.composition import validate_lines
from src.modules.recipes.services.tree import DraftLineRef, check_depth

MAX_BYTES = 5 * 1024 * 1024
DEFAULT_IMPORT_PORTIONS = 1
FIELDS = {
    "ingredient": ("Item Insumo", "Insumo", "Ingrediente"),
    "unit": ("Unidade de Medida", "Unidade"),
    "gross": ("Quantidade Bruta", "Peso Bruto"),
    "net": ("Quantidade Líquida", "Peso Líquido"),
    "factor": ("Fator de Correção", "FC"),
}
REQUIRED = ("ingredient", "unit", "gross")
LABELS = {
    "ficha tecnica": "name", "rendimento": "portions", "categoria": "category",
    "tipo de embalagem": "container", "detalhes": "description", "modo de preparo": "steps",
    "tempo de preparo": "time", "markup": "markup", "preco de venda": "price",
    "preco de venda ideal": "suggested_price", "preco da embalagem": "packaging",
    "mao de obra": "labor", "gastos adicionais": "additional", "outros valores": "fees",
    "peso": "weight", "codigo do produto": "product_code", "tamanho": "size",
    "custo total da receita": "calculated_total", "preco da porcao": "calculated_portion", "lucro": "calculated_profit",
}
CATEGORY_GROUPS = {
    "molho": "bases, molhos & caldos",
    "molhos": "bases, molhos & caldos",
    "caldo": "bases, molhos & caldos",
    "caldos": "bases, molhos & caldos",
    "prato principal": "pratos principais",
}
FOOTER_LABELS = {"utensilios necessarios", "equipamentos necessarios"}
UNITS = {
    "quilo": "kg", "quilos": "kg", "quilograma": "kg", "quilogramas": "kg", "quiligrama": "kg",
    "gr": "g", "grs": "g", "grama": "g", "gramas": "g",
    "litro": "l", "litros": "l", "lt": "l",
    "mililitro": "ml", "mililitros": "ml",
    "und": "un", "unds": "un", "unid": "un", "unidade": "un", "unidades": "un", "unidade de medida": "un",
}


class FileErrors:
    def import_file_too_large(self):
        return BadRequestError(message="O arquivo excede o limite de tamanho.")

    def import_too_many_rows(self):
        return BadRequestError(message="O arquivo excede o limite de 5.000 linhas.")

    def import_file_unsupported(self):
        return BadRequestError(message="Envie um arquivo CSV ou Excel (.xlsx) no modelo de ficha técnica.")


def template() -> bytes:
    book = Workbook()
    sheet = book.active
    sheet.title = "Ficha técnica"
    for row in [
        ["Ficha técnica:", "Exemplo de prato"], ["Rendimento:", 4], ["Categoria:", "Entrada"],
        ["Tipo de embalagem:"], ["Markup:", 2.3], ["Preço de venda:", 19.9],
        ["Mão de obra:", 0], ["Gastos adicionais:", 0], ["Preço da embalagem:", 0],
        ["Tempo de preparo:", 20], ["Detalhes:"],
        ["Item Insumo", "Marca", "Unidade de Medida", "Quantidade Bruta",
         "Quantidade Líquida", "Fator de Correção", "Custo Unitário", "Custo Total"],
        ["Farinha de trigo", None, "g", 100, 100],
        ["Modo de preparo:", "Misture os ingredientes."],
    ]:
        sheet.append(row)
    for column in "ABCDEFGH":
        sheet.column_dimensions[column].width = 25
    for cell in sheet[12]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="334155")
    for row in range(1, 12):
        sheet.cell(row, 1).font = Font(bold=True)
    sheet.freeze_panes = "A2"
    output = io.BytesIO()
    book.save(output)
    return output.getvalue()


def _text(value: object) -> str:
    return "" if value is None else str(value).strip()


def _key(value: str) -> str:
    return inventory.normalize_name(value)


def _format_name(value: str) -> str:
    name = " ".join(value.split()).lower()
    for index, character in enumerate(name):
        if character.isalpha():
            return name[:index] + character.upper() + name[index + 1:]
    return name


def _label(cell: str) -> tuple[str | None, str]:
    label, _, value = cell.partition(":")
    return LABELS.get(_key(label.removesuffix(" R$").strip())), value.strip()


def _header(row: list[str], mapping: dict[str, str]) -> bool:
    names = {_key(cell) for cell in row if cell}
    candidates = [set(map(_key, aliases)) | {_key(mapping.get(field, ""))}
                  for field, aliases in FIELDS.items()]
    recognized = sum(bool(names & aliases) for aliases in candidates)
    supporting = len(names & {"marca", "custo unitario", "custo total"})
    return recognized >= 2 or (recognized + supporting >= 3 and len(names) >= 4)


def _blocks(table, mapping):
    blocks = []
    current = None
    reading_items = False
    reading_steps = False
    for values in table:
        if not values:
            current = None
            reading_items = reading_steps = False
            continue
        row = list(map(_text, values))
        labels = [(index, *label) for index, cell in enumerate(row) if (label := _label(cell))[0]]
        start = next(((index, value) for index, kind, value in labels if kind == "name"), None)
        if start is not None:
            index, name = start
            end = next((position for position, _, _ in labels if position > index), len(row))
            name = name or next((cell for cell in row[index + 1:end] if cell), "")
            if name or ":" in row[index]:
                current = ({"name": name}, [], []) if name else None
                if current is not None:
                    blocks.append(current)
                reading_items = reading_steps = False
        if current is None:
            continue
        meta, headers, items = current
        if _header(row, mapping):
            headers[:] = row
            reading_items = True
            reading_steps = False
            continue
        if reading_items and any(_key(cell).rstrip(".:") in FOOTER_LABELS for cell in row):
            reading_items = False
            continue
        if labels:
            reading_items = False
            for offset, (index, kind, value) in enumerate(labels):
                end = labels[offset + 1][0] if offset + 1 < len(labels) else len(row)
                if value in ("R$", "(Taxas)"):
                    value = ""
                value = value or next((cell for cell in row[index + 1:end] if cell not in ("", "R$")), "")
                if kind != "name":
                    meta[kind] = value
                if kind == "steps":
                    reading_steps = True
        elif reading_items:
            items.append(row)
        elif reading_steps:
            step = " ".join(cell for cell in row if cell)
            if step:
                meta["steps"] = "\n".join(part for part in (meta["steps"], step) if part)
    return blocks


def _number(value: str, label: str) -> Decimal:
    value = value.removeprefix("R$").strip().replace(" ", "")
    if "," in value:
        value = value.replace(".", "").replace(",", ".")
    try:
        result = Decimal(value)
        if result.is_finite():
            return result
    except InvalidOperation:
        pass
    raise ValueError(f"Informe um valor válido para {label}.")


def _is_blank(value: str) -> bool:
    return value.removeprefix("R$").strip() in ("", "-", "–", "—")


def _optional(value: str, label: str) -> Decimal:
    return Decimal(0) if _is_blank(value) else _number(value, label)


def _menu_price(meta: dict[str, str]) -> str:
    price = meta.get("price", "")
    if _is_blank(price):
        price = meta.get("suggested_price", "")
    return "" if _is_blank(price) else price


def _quantity(value: str, label: str) -> Decimal:
    quantity = _number(value, label)
    if quantity <= 0:
        raise ValueError(f"{label} deve ser maior que zero.")
    return quantity


def _integer(value: str, label: str) -> int:
    # The original layout can include the unit beside a numeric yield, e.g. “14 porções”.
    if label == "rendimento":
        match = re.fullmatch(r"([0-9]+(?:[.,][0-9]+)?)\s*(?:porcoes?|porcao|un(?:d|id)?\.?)", _key(value))
        if match:
            value = match.group(1)
    number = _number(value, label)
    if number != number.to_integral_value():
        raise ValueError(f"{label} deve ser um número inteiro.")
    return int(number)


def _decimal(value: Decimal) -> str:
    return format(value.normalize(), "f")


async def _find_item(session, ctx, name, cache):
    key = _key(name)
    if key not in cache:
        ids = await inventory.search_item_ids(session, ctx, name)
        candidates = await inventory.get_stock_items(session, ctx, ids)
        cache[key] = next((item for item in candidates.values() if _key(item.name) == key and item.is_active), None)
    return cache[key]


async def _ingredient_options(session, ctx, name, unit, cache):
    key = _key(name)
    if ("catalog",) not in cache:
        cache[("catalog",)] = [
            (item_id, item_name, _key(item_name), base_unit)
            for item_id, item_name, base_unit in await inventory.list_active_item_names(session, ctx)
        ]
    option_key = (unit.value, key)
    if option_key in cache:
        return cache[option_key]
    ranked = []
    for item_id, item_name, normalized, base_unit in cache[("catalog",)]:
        if not inventory.is_compatible(unit, base_unit):
            continue
        similarity = SequenceMatcher(None, key, normalized, autojunk=False).ratio()
        if similarity >= 0.45:
            ranked.append((-similarity, normalized, str(item_id), item_name))
    options = [{"id": item_id, "name": name} for _, _, item_id, name in sorted(ranked)[:5]]
    cache[option_key] = options
    return options


def _active_category(name, categories):
    key = _key(name)
    if not key:
        return None
    singular_or_plural = key.removesuffix("s") if key.endswith("s") else f"{key}s"
    return categories.get(key) or categories.get(singular_or_plural) or categories.get(CATEGORY_GROUPS.get(key))


def _column_indices(headers: list[str], mapping: dict[str, str]) -> dict[str, int]:
    keys = [_key(header) for header in headers]
    indices = {}
    for field, column in mapping.items():
        if not column:
            continue
        chosen = _key(column)
        matches = [index for index, key in enumerate(keys) if key == chosen]
        aliases = {_key(alias) for alias in FIELDS[field]}
        # Standard aliases can vary per block. A custom association must match exactly.
        if not matches and chosen in aliases:
            matches = [index for index, key in enumerate(keys) if key in aliases]
        if len(matches) > 1:
            raise ValueError(f"Há mais de uma coluna correspondente a «{column}» nesta ficha.")
        if matches:
            indices[field] = matches[0]
    if any(field not in indices for field in REQUIRED):
        raise ValueError("A tabela do bloco precisa ter as colunas de insumo, unidade e quantidade bruta associadas.")
    if len(indices.values()) != len(set(indices.values())):
        raise ValueError("Cada coluna de ingredientes deve ser associada a um único campo nesta ficha.")
    return indices


async def _payload(session, ctx, meta, headers, raw_items, mapping, categories, cache, warnings, *, associations=None, review=None):
    category = _active_category(meta.get("category", ""), categories)
    if category is None:
        raise ValueError("A categoria da ficha deve estar cadastrada e ativa.")
    indices = _column_indices(headers, mapping)
    merged = {}
    unresolved = []
    for row in raw_items:
        def cell(field):
            index = indices.get(field)
            return row[index] if index is not None and index < len(row) else ""

        name = cell("ingredient")
        if not name:
            if cell("gross") and cell("gross") != "0":
                raise ValueError("Há uma quantidade bruta sem nome de insumo.")
            continue
        if not cell("unit") and not cell("gross"):
            warnings.append(f"{name}: linha sem unidade e quantidade ignorada.")
            continue
        unit_text = _key(cell("unit")).rstrip(".")
        try:
            unit = inventory.Unit(UNITS.get(unit_text, unit_text))
        except ValueError:
            raise ValueError(f"Unidade inválida para {name}.") from None
        association_key = f"{unit.value}:{_key(name)}"
        chosen = (associations or {}).get(association_key)
        if chosen is None:
            item = await _find_item(session, ctx, name, cache)
        else:
            if chosen not in cache:
                cache[chosen] = (await inventory.get_stock_items(session, ctx, [chosen])).get(chosen)
            item = cache[chosen]
        compatible = item is not None and inventory.is_compatible(unit, item.base_unit)
        if chosen is not None or not compatible:
            if review is not None and association_key not in review:
                review[association_key] = {
                    "key": association_key, "name": name, "unit": unit.value,
                    "selected": {"id": str(item.id), "name": item.name}
                    if chosen is not None and compatible and item.is_active else None,
                    "options": await _ingredient_options(session, ctx, name, unit, cache),
                }
        if not compatible or (chosen is not None and not item.is_active):
            unresolved.append(name)
            continue
        gross = _quantity(cell("gross"), f"quantidade bruta de {name}")
        net = _optional(cell("net"), f"quantidade líquida de {name}")
        if net < 0:
            raise ValueError(f"Quantidade líquida inválida para {name}.")
        if not net:
            factor = _optional(cell("factor"), f"fator de correção de {name}")
            if factor < 0:
                raise ValueError(f"Fator de correção inválido para {name}.")
            net = gross * factor if 0 < factor < 1 else gross / (factor or 1)
        if net > gross:
            raise ValueError(f"Quantidade líquida maior que a bruta para {name}.")
        if item.id in merged:
            saved_unit, saved_gross, saved_net = merged[item.id]
            original_factor = inventory.factor_to_base(saved_unit)
            current_factor = inventory.factor_to_base(unit)
            base_unit = inventory.Unit(item.base_unit.value)
            merged[item.id] = (base_unit, saved_gross * original_factor + gross * current_factor,
                               saved_net * original_factor + net * current_factor)
            warnings.append(f"{name}: ocorrências consolidadas.")
        else:
            merged[item.id] = (unit, gross, net)

    if unresolved:
        raise ValueError(f"Associe os insumos da planilha ao Estoque: {', '.join(dict.fromkeys(unresolved))}.")

    price = _menu_price(meta)
    portions = meta.get("portions", "")
    markup = meta.get("markup", "")
    prep_time = meta.get("time", "")
    details = [meta.get("description", "")]
    for key, label in (("weight", "Peso"), ("product_code", "Código do produto"), ("size", "Tamanho")):
        if value := meta.get(key):
            details.append(f"{label}: {value}")
    return ImportFinalDishRequest.model_validate({
        "recipe_type": "final_dish", "name": _format_name(meta["name"]), "category_id": category.id,
        "portions": DEFAULT_IMPORT_PORTIONS if _is_blank(portions) else _integer(portions, "rendimento"),
        "serving_container": meta.get("container") or None,
        "description": " · ".join(filter(None, details)) or None,
        "prep_time_minutes": None if _is_blank(prep_time) else _integer(prep_time, "tempo de preparo"),
        "steps": [line.strip() for line in meta.get("steps", "").splitlines() if line.strip()],
        "items": [{"inventory_item_id": item_id, "unit": unit, "gross_quantity": _decimal(gross),
                   "net_quantity": _decimal(net.quantize(Decimal("0.001")))}
                  for item_id, (unit, gross, net) in merged.items()],
        "markup": None if _is_blank(markup) else _decimal(_quantity(markup, "markup")),
        "menu_price": _decimal(_quantity(price, "preço de venda")) if price else None,
        "labor_cost": _decimal(_optional(meta.get("labor", ""), "mão de obra")),
        "additional_costs": _decimal(_optional(meta.get("additional", ""), "gastos adicionais")
                                     + _optional(meta.get("packaging", ""), "preço da embalagem")),
        "other_fees": _decimal(_optional(meta.get("fees", ""), "taxas")),
    })


async def preview(session: AsyncSession, ctx: SecurityContext, filename: str, data: bytes, mapping: dict[str, str],
                  associations: dict[str, uuid.UUID] | None = None):
    errors = FileErrors()
    if len(data) > MAX_BYTES:
        raise errors.import_file_too_large()
    extension = "." + filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    _, table = read_rows(data, extension, errors)
    blocks = _blocks(table, mapping)
    if not blocks:
        raise BadRequestError(message="Nenhum bloco identificado. Confira o campo Ficha técnica no cabeçalho.")
    headers = list(dict.fromkeys(header for _, block_headers, _ in blocks for header in block_headers if header))
    if not headers:
        raise BadRequestError(message="Nenhuma tabela de ingredientes identificada. Confira o modelo de ficha técnica.")
    by_key = {_key(header): header for header in headers}
    resolved = {
        field: by_key.get(_key(mapping[field]), "") if field in mapping else
        next((by_key[_key(alias)] for alias in aliases if _key(alias) in by_key), "")
        for field, aliases in FIELDS.items()
    }
    assigned = [_key(column) for column in resolved.values() if column]
    if len(assigned) != len(set(assigned)):
        raise BadRequestError(message="Associe cada coluna a um único campo.")
    missing = [field for field in REQUIRED if not resolved[field]]
    rows, payloads = [], {}
    if not missing:
        categories = {category.normalized_name: category for category in
                      await repository.list_active_categories(session, company_id=ctx.company_id)}
        seen, cache, unmatched_categories = set(), {}, {}
        for index, (meta, block_headers, raw_items) in enumerate(blocks, 1):
            written_category = meta.get("category", "")
            row = {"id": index, "name": _format_name(meta["name"]), "category": _format_name(written_category),
                   "portions": meta.get("portions", ""), "items": len(raw_items), "price": _menu_price(meta),
                   "status": "valid", "errors": [], "warnings": [], "composition": []}
            rows.append(row)
            key = _key(meta["name"])
            if key in seen or await repository.find_recipe_by_normalized_name(
                session, company_id=ctx.company_id, normalized_name=key,
            ):
                row.update(status="duplicate", errors=["Já existe uma ficha com este nome no arquivo ou no sistema."])
                continue
            seen.add(key)
            category = _active_category(written_category, categories)
            if category is None:
                if not written_category:
                    row.update(status="invalid", errors=["Informe a categoria da ficha na planilha."])
                    continue
                key = _key(written_category)
                if key not in unmatched_categories:
                    unmatched_categories[key] = await repository.find_category_by_normalized_name(
                        session, company_id=ctx.company_id, normalized_name=key,
                    )
                existing = unmatched_categories[key]
                action = "reactivate" if existing else "create"
                guidance = (f"Reative a categoria «{existing.name}» para importar esta ficha." if existing else
                            f"Cadastre a categoria «{written_category}» para importar esta ficha.")
                row["category_action"] = action
                row["can_manage_category"] = ctx.role == CompanyRole.ADMIN
                if not row["can_manage_category"]:
                    guidance = f"Peça a um administrador. {guidance}"
                row.update(status="invalid", errors=[guidance])
                continue
            row["category"] = _format_name(category.name)
            ingredient_review = {}
            try:
                payload = await _payload(
                    session, ctx, meta, block_headers, raw_items, resolved, categories, cache, row["warnings"],
                    associations=associations, review=ingredient_review,
                )
                lines = await validate_lines(session, ctx, payload.items)
                await check_depth(session, ctx, recipe=None, recipe_type=RecipeType.FINAL_DISH, lines=[DraftLineRef(index=line.index, item_id=line.item.id) for line in lines])
                payloads[index] = payload
                row["portions"] = str(payload.portions)
                row["items"] = len(payload.items)
                row["composition"] = [
                    {"name": line.item.name, "unit": line.unit.value, "gross": _decimal(line.gross_quantity),
                     "net": _decimal(line.net_quantity)}
                    for line in lines
                ]
                row["warnings"] = list(dict.fromkeys(row["warnings"]))
            except ValidationError as error:
                row.update(status="invalid", errors=[f"{'.'.join(map(str, e['loc']))}: {e['msg']}" for e in error.errors()][:8])
            except (ValueError, AppError) as error:
                row.update(status="invalid", errors=[error.message if isinstance(error, AppError) else str(error)])
            if ingredient_review:
                row["ingredient_review"] = list(ingredient_review.values())
    snapshot = {
        "mapping": resolved,
        "recipes": {index: payload.model_dump(mode="json") for index, payload in payloads.items()},
    }
    fingerprint = hashlib.sha256(data + b"\0" + json.dumps(snapshot, sort_keys=True).encode()).hexdigest()
    return {"headers": headers, "mapping": resolved, "missing": missing, "rows": rows, "file_hash": fingerprint}, payloads


async def confirm(session, ctx, filename, data, mapping, fingerprint, ids, associations=None):
    await repository.lock_company_recipes(session, company_id=ctx.company_id)
    result, payloads = await preview(session, ctx, filename, data, mapping, associations)
    if fingerprint != result["file_hash"] or not ids or any(item not in payloads for item in ids):
        raise ConflictError(message="A seleção mudou ou contém fichas inválidas. Atualize a prévia.")
    for item in dict.fromkeys(ids):
        await recipes.stage_recipe(session, ctx, payloads[item])
    await session.commit()
    return {"created": len(set(ids))}
