# Error codes of the sales module. Codes are stable (the frontend relies on them); messages are
# shown to the end user, hence PT-BR. Each factory arrives with the spec that uses it (Sales 01 §6.4).
import uuid
from collections.abc import Iterable, Mapping, Sequence
from datetime import date

from fastapi import status

from src.core.errors import AppError, ConflictError, NotFoundError  # noqa: F401
from src.core.schemas import ErrorDetail
from src.modules.sales.constants import CLOSED_DAYS_CODES_SHOWN, CLOSED_DAYS_DETAILS_SHOWN

_BY_PRODUCT = "Gere o relatório agrupado por Produto/Serviço."


def _unprocessable(code: str, message: str, field: str | None = None, details: list[ErrorDetail] | None = None) -> AppError:
    return AppError(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, code=code, message=message, field=field, details=details
    )


# --- import (Sales 02) ------------------------------------------------------------------------


def import_file_unsupported() -> AppError:
    return _unprocessable(
        "IMPORT_FILE_UNSUPPORTED", "Use um arquivo CSV ou Excel (.xlsx) do relatório de vendas do caixa.", "file"
    )


def import_file_too_large() -> AppError:
    return _unprocessable("IMPORT_FILE_TOO_LARGE", "O arquivo passa de 5 MB. Gere o relatório de um período menor.", "file")


def import_too_many_rows() -> AppError:
    return _unprocessable(
        "IMPORT_TOO_MANY_ROWS", "O arquivo tem mais de 5.000 linhas. Gere o relatório de um período menor.", "file"
    )


_COLUMN_NAMES = {"code_column": "código", "name_column": "nome", "quantity_column": "quantidade"}


def _missing_columns_text(missing: Sequence[str]) -> str:
    names = [_COLUMN_NAMES[field] for field in _COLUMN_NAMES if field in missing]
    if not names:  # a column of the form that is not in the file
        return "Não encontramos as colunas de código e quantidade."
    if len(names) == 1:
        return f"Não encontramos a coluna de {names[0]}."
    return f"Não encontramos as colunas de {', '.join(names[:-1])} e {names[-1]}."


def import_columns_not_found(
    headers: Iterable[str],
    field: str | None = None,
    *,
    missing: Sequence[str] = (),
    detected: Mapping[str, str] | None = None,
) -> AppError:
    """`detected.*` keeps the recognized columns apart from `headers` and from the form fields: the
    screen fills the choice with them (decision 242)."""
    details = [ErrorDetail(field="headers", message=header) for header in headers]
    details += [ErrorDetail(field=f"detected.{name}", message=header) for name, header in (detected or {}).items()]
    return _unprocessable(
        "IMPORT_COLUMNS_NOT_FOUND", f"{_missing_columns_text(missing)} {_BY_PRODUCT}", field, details
    )


def import_duplicated_codes(codes: Iterable[str]) -> AppError:
    return _unprocessable(
        "IMPORT_DUPLICATED_CODES",
        f"O relatório repete códigos de produto. {_BY_PRODUCT}",
        "file",
        [ErrorDetail(field="code", message=code) for code in codes],
    )


def import_empty() -> AppError:
    return _unprocessable("IMPORT_EMPTY", "O arquivo não tem nenhuma venda para lançar.", "file")


def import_numbers_ambiguous(text: str, as_thousands: str, as_decimal: str) -> AppError:
    return _unprocessable(
        "IMPORT_NUMBERS_AMBIGUOUS",
        f"As quantidades estão como texto e podem ser lidas de dois jeitos (“{text}” é {as_thousands} ou "
        f"{as_decimal}). Salve a coluna de quantidade como número e envie de novo.",
        "file",
    )


def file_already_posted(posting_id: uuid.UUID, code: str, posted_on: date) -> AppError:
    return ConflictError(
        code="FILE_ALREADY_POSTED",
        message=f"Este arquivo já foi lançado em {posted_on:%d/%m/%Y} ({code}).",
        details=[ErrorDetail(field=str(posting_id), message=code)],
    )


# --- pairing (Sales 03) -----------------------------------------------------------------------

RECIPE_TARGET_MESSAGE = "Escolha uma ficha ativa de prato."
ITEM_TARGET_MESSAGE = "Escolha um insumo comprado ativo."
ITEM_NOT_IN_UNITS_MESSAGE = "O item de revenda precisa estar em unidades (un)."
ITEM_NOT_RESALE_MESSAGE = "Este insumo não é um item de revenda."


def link_target_invalid(field: str, message: str) -> AppError:
    return _unprocessable("LINK_TARGET_INVALID", message, field)


def link_not_found() -> AppError:
    return NotFoundError(code="LINK_NOT_FOUND", message="Vínculo não encontrado.")


# --- period and manual entry (Sales 04) ---------------------------------------------------------

PERIOD_END_BEFORE_START = "O fim do período deve ser depois do início."
PERIOD_END_AFTER_TODAY = "O fim do período não pode passar de hoje."
PERIOD_START_AFTER_TODAY = "O início do período não pode passar de hoje."


def period_invalid(field: str, message: str) -> AppError:
    return _unprocessable("PERIOD_INVALID", message, field)


def period_too_long() -> AppError:
    return _unprocessable("PERIOD_TOO_LONG", "O período pode ter no máximo 92 dias.", "period_end")


def item_not_markable() -> AppError:
    return _unprocessable(
        "ITEM_NOT_MARKABLE", "Só insumos comprados ativos em unidades (un) podem ser itens de revenda.", "item_id"
    )


def item_not_found() -> AppError:
    return NotFoundError(code="ITEM_NOT_FOUND", message="Insumo não encontrado.")


# --- days without sales (Sales 26) ----------------------------------------------------------------

CLOSED_DAYS_END_BEFORE_START = "O fim deve ser igual ou depois do início."
CLOSED_DAYS_TOO_MANY = "Marque no máximo 31 dias por vez."
CLOSED_DAYS_FUTURE = "Só dias até hoje podem ser marcados."
CLOSED_DAYS_TOO_OLD = "Só dias dos últimos 366 dias podem ser marcados."


def day_has_sales(postings: Sequence[tuple[uuid.UUID, str]]) -> AppError:
    """postings: (id, code) of the confirmed postings that cover some of the days asked."""
    codes = [code for _, code in postings]
    named = ", ".join(codes[:CLOSED_DAYS_CODES_SHOWN])
    if len(codes) > CLOSED_DAYS_CODES_SHOWN:
        named = f"{named} e mais {len(codes) - CLOSED_DAYS_CODES_SHOWN}"
    return ConflictError(
        code="DAY_HAS_SALES",
        message=f"Já há venda lançada em parte desses dias ({named}). Cancele o lançamento antes de marcar.",
        details=[
            ErrorDetail(field=str(posting_id), message=code)
            for posting_id, code in postings[:CLOSED_DAYS_DETAILS_SHOWN]
        ],
    )


def closed_days_invalid(field: str, message: str) -> AppError:
    return _unprocessable("CLOSED_DAYS_INVALID", message, field)


def closed_day_not_found() -> AppError:
    return NotFoundError(code="CLOSED_DAY_NOT_FOUND", message="Este dia não está marcado como sem vendas.")


def closed_days_period_too_long() -> AppError:
    return _unprocessable("PERIOD_TOO_LONG", "O período pode ter no máximo 366 dias.", "end")


# --- review (Sales 05) --------------------------------------------------------------------------

PRODUCTS_NOT_LINKED_SHOWN = 20


def product_not_linked(codes: Iterable[str]) -> AppError:
    return ConflictError(
        code="PRODUCT_NOT_LINKED",
        message="Há produtos sem vínculo. Volte ao pareamento.",
        details=[ErrorDetail(field="code", message=code) for code in list(codes)[:PRODUCTS_NOT_LINKED_SHOWN]],
    )


def nothing_to_post() -> AppError:
    return _unprocessable("NOTHING_TO_POST", "Nada para lançar: todos os produtos estão em Ignorar.")


def duplicated_line(index: int) -> AppError:
    return _unprocessable("DUPLICATED_LINE", "Este item já foi adicionado.", f"lines.{index}")


# --- overlapping postings (Sales 27) ----------------------------------------------------------------


def overlap_invalid() -> AppError:
    return _unprocessable("OVERLAP_INVALID", "Este lançamento não tem dias em comum com o outro.", "posting_ids")


# --- reversal and history (Sales 08) ------------------------------------------------------------


def posting_not_found() -> AppError:
    return NotFoundError(code="POSTING_NOT_FOUND", message="Lançamento não encontrado.")


def posting_already_reversed() -> AppError:
    return ConflictError(code="POSTING_ALREADY_REVERSED", message="Este lançamento já foi estornado.")
