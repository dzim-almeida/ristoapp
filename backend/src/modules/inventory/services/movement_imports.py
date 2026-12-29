"""Review and atomically register spreadsheet movements through the stock ledger."""

import csv
import hashlib
import io
import json
import re
import uuid
from decimal import Decimal, InvalidOperation
from pathlib import Path

from pydantic import TypeAdapter, ValidationError
from sqlalchemy import func, select

from src.core.errors import AppError
from src.core.tabular import read_rows
from src.modules.inventory import errors
from src.modules.inventory.database import repository
from src.modules.inventory.normalization import normalize_name
from src.modules.inventory.services.items import normalize_sku
from src.modules.inventory.schemas.movements import CreateMovementRequest
from src.modules.inventory.services import movements

HEADERS = {
    "type": "Tipo", "item": "Insumo", "unit": "Unidade", "quantity": "Quantidade",
    "cost": "Custo total", "reason": "Motivo", "notes": "Observações",
}
PURCHASE_HEADERS = {
    "item": ("insumo", "produto"),
    "quantity": ("qtd. comprada", "qtd comprada", "quantidade comprada"),
    "cost": ("compra (r$)", "compras (r$)", "valor da compra (r$)"),
}
REQUIRED = ("type", "item", "unit", "quantity")
TYPES = {"entrada": "purchase", "saida": "production_use", "perda": "waste"}
REQUEST = TypeAdapter(CreateMovementRequest)
MAX_ROWS = 500


def template() -> bytes:
    stream = io.StringIO()
    writer = csv.writer(stream, delimiter=";")
    writer.writerow(HEADERS.values())
    writer.writerows([
        ("Entrada", "Farinha de trigo", "kg", "5", "35,00", "Compra", ""),
        ("Saída", "Farinha de trigo", "kg", "1", "", "Preparo", ""),
        ("Perda", "Farinha de trigo", "kg", "0,5", "", "Embalagem danificada", ""),
    ])
    return ("\ufeff" + stream.getvalue()).encode()


def _cell(value):
    return "" if value is None else (format(value, ".15g") if isinstance(value, float) else str(value).strip())


def _decimal(value: str) -> str:
    value = value.removeprefix("R$").strip().replace(" ", "")
    if re.fullmatch(r"[+-]?\d{1,3}(?:\.\d{3})+,\d+", value):
        value = value.replace(".", "")
    return value.replace(",", ".")


def _purchase_header(cells):
    names = {normalize_name(_cell(cell)) for cell in cells}
    return all(names.intersection(aliases) for aliases in PURCHASE_HEADERS.values())


def _zero(value: str) -> bool:
    try:
        return Decimal(_decimal(value)) == 0
    except InvalidOperation:
        return False


def _section(cells) -> str:
    values = [_cell(cell) for cell in cells]
    if values and re.match(r"^semana\b", normalize_name(values[0])) and not any(values[1:]):
        return values[0]
    return ""


async def _prepare(session, ctx, filename, data, mapping):
    _, table = read_rows(data, Path(filename).suffix.lower(), errors)
    if not table:
        raise errors.import_empty()
    header_index = next((i for i, cells in enumerate(table) if _purchase_header(cells)), 0)
    purchase_report = _purchase_header(table[header_index])
    headers = [_cell(value) for value in table[header_index]]
    normalized = [normalize_name(value) for value in headers]
    resolved, indices = {}, {}
    for field, label in HEADERS.items():
        default = normalize_name(label)
        allowed = (normalize_name(mapping[field]),) if field in mapping else (
            PURCHASE_HEADERS.get(field, (default,)) if purchase_report else (default,)
        )
        matches = [i for i, name in enumerate(normalized) if name and name in allowed]
        if len(matches) > 1:
            raise errors.import_headers("Há colunas com o mesmo nome.")
        if matches:
            indices[field] = matches[0]
        resolved[field] = headers[matches[0]] if matches else ""
    if len(set(indices.values())) != len(indices):
        raise errors.import_headers("Associe cada coluna a um campo diferente.")
    required = ("item", "quantity", "cost") if purchase_report else REQUIRED
    missing = [field for field in required if not resolved[field]]
    result = {
        "headers": headers, "mapping": resolved, "missing": missing, "rows": [], "file_hash": "",
        "purchase_report": purchase_report,
    }
    payloads = {}
    file_key = hashlib.sha256(data).hexdigest()
    if not missing:
        cache = {}
        section = next((title for cells in reversed(table[:header_index]) if (title := _section(cells))), "")
        for line, cells in enumerate(table[header_index + 1:], start=header_index + 2):
            if purchase_report:
                if title := _section(cells):
                    section = title
                    continue
                if _purchase_header(cells):
                    current = [normalize_name(_cell(cell)) for cell in cells]
                    if any(index >= len(current) or current[index] != normalized[index] for index in indices.values()):
                        raise errors.import_headers("As seções do relatório precisam usar as mesmas colunas.")
                    continue
            values = {
                field: _cell(cells[index]) if (index := indices.get(field)) is not None and index < len(cells) else ""
                for field in HEADERS
            }
            if purchase_report:
                if _zero(values["quantity"]) and (not values["cost"] or _zero(values["cost"])):
                    continue
                if not resolved["type"]:
                    values["type"] = "Entrada"
                if not values["reason"]:
                    values["reason"] = "Compra"
                if section and not values["notes"]:
                    values["notes"] = section
            if len(result["rows"]) >= MAX_ROWS:
                raise errors.import_headers("Importe até 500 movimentações por arquivo.")
            row = {"line": line, "values": values, "status": "valid", "errors": []}
            result["rows"].append(row)
            movement_id = uuid.uuid5(ctx.company_id, f"movement-import:{file_key}:{line}")
            if await repository.get_movement(session, company_id=ctx.company_id, movement_id=movement_id):
                row.update(status="duplicate", errors=["Esta linha já foi importada."])
                continue
            try:
                kind = TYPES.get(normalize_name(values["type"]))
                if kind is None:
                    raise ValueError("Tipo: informe Entrada, Saída ou Perda.")
                name = values["item"]
                if not name:
                    raise ValueError("Insumo: informe o nome ou SKU de um insumo ativo.")
                if name not in cache:
                    cache[name] = await repository.find_item_by_normalized_name(
                        session, company_id=ctx.company_id, normalized_name=normalize_name(name),
                    ) or await repository.find_item_by_normalized_sku(
                        session, company_id=ctx.company_id, normalized_sku=normalize_sku(name),
                    )
                item = cache[name]
                if item is None or not item.is_active:
                    raise ValueError("Insumo: informe o nome ou SKU de um insumo ativo.")
                if purchase_report and not resolved["unit"]:
                    values["unit"] = item.unit
                body = {
                    "movement_type": kind, "item_id": item.id, "unit": values["unit"].lower(),
                    "quantity": _decimal(values["quantity"]), "reason": values["reason"] or None,
                    "notes": values["notes"] or None,
                }
                if kind == "purchase":
                    if not values["cost"]:
                        raise ValueError("Custo total: informe o custo da entrada.")
                    body["cost"] = {"total_value": _decimal(values["cost"])}
                elif values["cost"]:
                    raise ValueError("Custo total: preencha somente para Entrada.")
                elif not values["reason"]:
                    raise ValueError("Motivo: preencha para Saída ou Perda.")
                payloads[line] = (movement_id, REQUEST.validate_python(body))
            except ValidationError as exc:
                row.update(status="invalid", errors=[
                    f"{HEADERS.get(str(detail['loc'][1]) if len(detail['loc']) > 1 else '', 'Linha')}: {detail['msg'].removeprefix('Value error, ')}"
                    for detail in exc.errors(include_input=False, include_url=False)
                ])
            except ValueError as exc:
                row.update(status="invalid", errors=[str(exc)])
    snapshot = {line: payload.model_dump(mode="json") for line, (_, payload) in payloads.items()}
    result["file_hash"] = hashlib.sha256(
        data + b"\0" + json.dumps([resolved, snapshot], sort_keys=True).encode()
    ).hexdigest()
    return result, payloads


async def preview(session, ctx, filename, data, mapping):
    result, payloads = await _prepare(session, ctx, filename, data, mapping)
    if payloads:
        transaction = await session.begin_nested()
        try:
            for row in result["rows"]:
                if row["line"] not in payloads:
                    continue
                movement_id, payload = payloads[row["line"]]
                try:
                    async with session.begin_nested():
                        await movements.stage_movement(session, ctx, payload, movement_id=movement_id)
                except AppError as exc:
                    row.update(status="invalid", errors=[exc.message])
        finally:
            await transaction.rollback()
    return result


async def confirm(session, ctx, filename, data, mapping, fingerprint, lines):
    if not lines or len(lines) != len(set(lines)):
        raise errors.import_selection("Selecione ao menos uma linha válida, sem repetições.")
    await session.execute(select(func.pg_advisory_xact_lock(func.hashtextextended(f"movement-import:{ctx.company_id}", 0))))
    result, payloads = await _prepare(session, ctx, filename, data, mapping)
    if fingerprint != result["file_hash"] or any(line not in payloads for line in lines):
        raise errors.import_changed()
    try:
        for line in sorted(lines):
            movement_id, payload = payloads[line]
            try:
                await movements.stage_movement(session, ctx, payload, movement_id=movement_id)
            except AppError as exc:
                raise errors.import_selection(f"Linha {line}: {exc.message}") from None
        await session.commit()
    except Exception:
        await session.rollback()
        raise
    return {"created": len(lines)}
