# Error codes of the sales module. Codes are stable (the frontend relies on them); messages are
# shown to the end user, hence PT-BR. Each factory arrives with the spec that uses it (Sales 01 §6.4).
import uuid
from collections.abc import Iterable
from datetime import datetime

from fastapi import status

from src.core.errors import AppError, ConflictError, NotFoundError  # noqa: F401
from src.core.schemas import ErrorDetail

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


def import_columns_not_found(headers: Iterable[str], field: str | None = None) -> AppError:
    return _unprocessable(
        "IMPORT_COLUMNS_NOT_FOUND",
        f"Não encontramos as colunas de código e quantidade. {_BY_PRODUCT}",
        field,
        [ErrorDetail(field="headers", message=header) for header in headers],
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


def file_already_posted(posting_id: uuid.UUID, code: str, confirmed_at: datetime) -> AppError:
    return ConflictError(
        code="FILE_ALREADY_POSTED",
        message=f"Este arquivo já foi lançado em {confirmed_at:%d/%m/%Y} ({code}).",
        details=[ErrorDetail(field=str(posting_id), message=code)],
    )
