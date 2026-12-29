"""Preview and atomic registration of raw ingredients from a CSV/XLSX workbook."""

import csv
import hashlib
import io
import json
import logging
import uuid
from decimal import Decimal, InvalidOperation
from pathlib import Path

from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.errors import PYDANTIC_VALUE_ERROR_PREFIX
from src.core.tabular import Cell, read_rows
from src.modules.auth.public import CompanyRole, SecurityContext
from src.modules.inventory import errors
from src.modules.inventory.database.model import (
    InventoryCategory,
    InventoryGroup,
    InventoryGroupCategory,
    InventoryItem,
)
from src.modules.inventory.normalization import normalize_name
from src.modules.inventory.schemas.items import ImportItemRequest
from src.modules.inventory.services import items

FIELDS = (
    "name", "sku", "group", "category", "unit", "min_stock", "max_stock", "initial_stock", "initial_cost",
    "correction_factor",
)  # fmt: skip
# The group is required and the category optional (groups decision 12, Inventory 47 §6.7)
REQUIRED = ("name", "group", "unit", "initial_stock")
HEADERS = {
    "name": "Nome", "sku": "SKU", "group": "Grupo", "category": "Categoria", "unit": "Unidade",
    "min_stock": "Estoque mínimo", "max_stock": "Estoque máximo",
    "initial_stock": "Saldo inicial", "initial_cost": "Custo inicial total",
    "correction_factor": "Fator de Correção",
}
DECIMAL_FIELDS = frozenset({"min_stock", "max_stock", "initial_stock", "initial_cost", "correction_factor"})
MAX_BYTES = 5 * 1024 * 1024
logger = logging.getLogger(__name__)


def template() -> bytes:
    output = io.StringIO()
    writer = csv.writer(output, delimiter=";")
    writer.writerow([HEADERS[field] for field in FIELDS])
    writer.writerow(["Farinha de trigo", "FAR-001", "Mercearia", "Secos", "kg", "1", "20", "5", "35,00", "1,00"])
    return ("\ufeff" + output.getvalue()).encode("utf-8")


def _cell(value: Cell, *, numeric: bool = False) -> str:
    if numeric and isinstance(value, float):
        # XLSX numeric cells can include binary float noise beyond Excel's 15 significant digits.
        return format(Decimal(format(value, ".15g")), "f")
    return "" if value is None else str(value).strip()


def _number(value: str, field: str) -> str:
    """Accept decimal comma and conventional decimal point; reject ambiguous thousands."""
    value = value.strip().replace(" ", "")
    if "," in value and "." in value:
        raise ValueError(f"{HEADERS[field]}: não use separadores de milhar.")
    value = value.replace(",", ".")
    try:
        result = Decimal(value)
        if not result.is_finite():
            raise ValueError
    except (InvalidOperation, ValueError):
        raise ValueError(f"{HEADERS[field]}: informe um número válido.") from None
    return str(result)


def _equivalent(key: str) -> str:
    """The same name in singular or plural ("carne" and "carnes")."""
    return key.removesuffix("s") if key.endswith("s") else f"{key}s"


def _find(by_key: dict, key: str):
    if not key:
        return None
    return by_key.get(key) or by_key.get(_equivalent(key))


def _guidance(ctx: SecurityContext, text: str) -> str:
    """What to do in Grupos; only the admin does it there (groups decision 15)."""
    return text if ctx.role == CompanyRole.ADMIN else f"Peça a um administrador. {text}"


def _validation_messages(error: ValidationError) -> list[str]:
    messages = []
    for detail in error.errors(include_input=False, include_url=False):
        field = detail["loc"][0] if detail["loc"] else ""
        if detail["loc"] == ("initial_stock", "unit"):
            field = "unit"
        label = HEADERS.get(field, "Linha")
        context = detail.get("ctx") or {}
        match detail["type"]:
            case "string_too_long" | "too_long":
                message = f"Use no máximo {context['max_length']} caracteres."
            case "string_too_short" | "too_short":
                message = f"Informe pelo menos {context['min_length']} caracteres."
            case "string_pattern_mismatch":
                message = "Use apenas letras sem acento, números, espaços, ponto, hífen, barra ou sublinhado."
            case "greater_than":
                message = f"Informe um valor maior que {context['gt']}."
            case "greater_than_equal":
                message = f"Informe um valor igual ou maior que {context['ge']}."
            case "less_than_equal":
                message = f"Informe um valor de até {context['le']}."
            case "decimal_max_places":
                message = f"Use no máximo {context['decimal_places']} casas decimais."
            case "enum" if field == "unit":
                message = "Use kg, g, l, ml ou un."
            case "value_error":
                message = detail["msg"].removeprefix(PYDANTIC_VALUE_ERROR_PREFIX)
            case _:
                message = "Confira o valor informado."
        messages.append(f"{label}: {message}")
    return list(dict.fromkeys(messages))


def _fingerprint(
    data: bytes, mapping: dict[str, str], payloads: dict[int, ImportItemRequest] | None = None,
) -> str:
    """Bind the reviewed file and columns to the exact records and quantities it will create."""
    snapshot = {
        "mapping": mapping,
        "items": {line: payload.model_dump(mode="json") for line, payload in (payloads or {}).items()},
    }
    return hashlib.sha256(data + b"\0" + json.dumps(snapshot, sort_keys=True).encode()).hexdigest()


async def preview(
    session: AsyncSession, ctx: SecurityContext, name: str, data: bytes, mapping: dict[str, str]
) -> dict:
    if len(data) > MAX_BYTES:
        raise errors.import_file_too_large()
    extension = Path(name).suffix.lower()
    _, table = read_rows(data, extension, errors)
    if not table:
        raise errors.import_empty()
    headers = [_cell(cell) for cell in table[0]]
    if len({normalize_name(h) for h in headers}) != len(headers):
        raise errors.import_headers("Há colunas com o mesmo nome.")
    indices = {}
    missing = []
    for field in FIELDS:
        requested = mapping[field] if field in mapping else HEADERS[field]
        matching = [i for i, header in enumerate(headers) if requested and normalize_name(header) == normalize_name(requested)]
        if not matching and field in REQUIRED:
            missing.append(field)
        if matching:
            indices[field] = matching[0]
    if len(indices.values()) != len(set(indices.values())):
        raise errors.import_headers("Cada coluna deve corresponder a um só campo.")
    resolved = {field: headers[indices[field]] if field in indices else "" for field in FIELDS}
    if missing:
        return {
            "file_hash": _fingerprint(data, resolved), "headers": headers,
            "mapping": resolved, "rows": [], "missing": missing, "payloads": {},
        }

    # Groups, categories and links of the company: the import creates none of them (groups decision 12)
    groups = (await session.scalars(select(InventoryGroup).where(InventoryGroup.company_id == ctx.company_id))).all()
    group_by_name = {group.normalized_name: group for group in groups}
    categories = (
        await session.scalars(select(InventoryCategory).where(InventoryCategory.company_id == ctx.company_id))
    ).all()
    category_by_name = {category.normalized_name: category for category in categories}
    category_by_id = {category.id: category for category in categories}
    linked: dict[uuid.UUID, dict[str, InventoryCategory]] = {}
    links = (
        await session.execute(
            select(InventoryGroupCategory.group_id, InventoryGroupCategory.category_id).where(
                InventoryGroupCategory.company_id == ctx.company_id
            )
        )
    ).all()
    for group_id, category_id in links:
        category = category_by_id[category_id]
        linked.setdefault(group_id, {})[category.normalized_name] = category
    existing = (
        await session.scalars(select(InventoryItem).where(InventoryItem.company_id == ctx.company_id))
    ).all()
    names = {item.normalized_name for item in existing}
    skus = {item.normalized_sku for item in existing if item.normalized_sku}
    seen_names: set[str] = set()
    seen_skus: set[str] = set()
    rows = []
    payloads: dict[int, ImportItemRequest] = {}
    for line, cells in enumerate(table[1:], start=2):
        raw = {
            field: _cell(cells[index], numeric=field in DECIMAL_FIELDS) if index < len(cells) else ""
            for field, index in indices.items()
        }
        raw.setdefault("category", "")
        raw.setdefault("min_stock", "")
        raw.setdefault("max_stock", "")
        raw.setdefault("sku", "")
        raw.setdefault("initial_cost", "")
        raw.setdefault("correction_factor", "")
        row_errors = []
        status = "valid"
        written_group, written_category = raw["group"], raw["category"]
        group_key, category_key = normalize_name(written_group), normalize_name(written_category)
        group = _find(group_by_name, group_key)
        category = None
        if group is not None:
            raw["group"] = group.name
        if not group_key:
            row_errors.append("Informe o grupo do insumo na planilha.")
        elif group is None:
            row_errors.append(_guidance(ctx, f"Cadastre o grupo «{written_group}» em Grupos para importar este insumo."))
        elif category_key:
            category = _find(linked.get(group.id, {}), category_key)
            existing = _find(category_by_name, category_key)
            guidance = None
            if category is not None and not category.is_active:
                guidance = f"Reative a categoria «{category.name}» em Grupos para importar este insumo."
            elif category is None and existing is not None:
                guidance = (
                    f"Vincule a categoria «{existing.name}» ao grupo «{group.name}» em Grupos para importar este insumo."
                )
            elif category is None:
                guidance = (
                    f"Cadastre a categoria «{written_category}» no grupo «{group.name}» em Grupos "
                    "para importar este insumo."
                )
            if guidance is None:
                raw["category"] = category.name
            else:
                category = None
                row_errors.append(_guidance(ctx, guidance))
        payload = None
        try:
            quantity = _number(raw["initial_stock"], "initial_stock")
            cost = _number(raw["initial_cost"], "initial_cost") if raw["initial_cost"] else None
            factor = raw["correction_factor"]
            payload = ImportItemRequest.model_validate(
                {
                    "name": raw["name"],
                    "sku": raw["sku"] or None,
                    "group_id": group.id if group else uuid.UUID(int=0),
                    "category_id": category.id if category else None,
                    "unit": raw["unit"].lower(),
                    "min_stock": _number(raw["min_stock"], "min_stock") if raw["min_stock"] else None,
                    "max_stock": _number(raw["max_stock"], "max_stock") if raw["max_stock"] else None,
                    "initial_stock": {"quantity": quantity, "unit": raw["unit"].lower()},
                    "initial_cost": {"total_value": cost} if cost is not None else None,
                    **({"correction_factor": _number(factor, "correction_factor")} if factor else {}),
                }
            )
            if Decimal(quantity) > 0 and cost is None:
                row_errors.append("Informe o custo total para o saldo inicial.")
        except ValidationError as exc:
            row_errors.extend(_validation_messages(exc))
        except ValueError as exc:
            row_errors.append(str(exc))
        key = normalize_name(raw["name"])
        sku = raw["sku"].casefold()
        if key in names or key in seen_names or (sku and (sku in skus or sku in seen_skus)):
            status = "duplicate"
            row_errors.append("Nome ou SKU já cadastrado ou repetido neste arquivo; linha ignorada.")
        elif row_errors:
            status = "invalid"
        if key:
            seen_names.add(key)
        if sku:
            seen_skus.add(sku)
        row = {"line": line, "status": status, "values": raw, "errors": row_errors}
        if group is not None and written_group != group.name:
            row["original_group"] = written_group
        if category is not None and written_category != category.name:
            row["original_category"] = written_category
        rows.append(row)
        if status == "valid" and payload is not None:
            if not raw["correction_factor"]:
                raw["correction_factor"] = format(payload.correction_factor, "f")
            payloads[line] = payload
    return {
        "file_hash": _fingerprint(data, resolved, payloads), "headers": headers,
        "mapping": resolved, "rows": rows, "payloads": payloads,
    }


async def confirm(
    session: AsyncSession, ctx: SecurityContext, name: str, data: bytes,
    mapping: dict[str, str], file_hash: str, lines: list[int],
) -> dict:
    if not lines or len(lines) != len(set(lines)):
        raise errors.import_selection("Selecione ao menos uma linha válida, sem repetições.")
    result = await preview(session, ctx, name, data, mapping)
    if result["file_hash"] != file_hash:
        raise errors.import_changed()
    if any(line not in result["payloads"] for line in lines):
        raise errors.import_review_required()
    try:
        for line in lines:
            await items.stage_item(session, ctx, result["payloads"][line])
        await session.commit()
    except Exception:
        await session.rollback()
        raise
    logger.info(
        "inventory_import_confirmed",
        extra={"company_id": str(ctx.company_id), "actor_id": str(ctx.user_id), "created_count": len(lines)},
    )
    return {"created": len(lines)}


def public_preview(result: dict) -> dict:
    return {key: result[key] for key in ("file_hash", "headers", "mapping", "rows")} | {
        "missing": result.get("missing", []),
    }
