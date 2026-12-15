"""Sales adapter for the shared tabular upload reader."""

from typing import Literal

from openpyxl import load_workbook

from src.core.tabular import Table, read_rows as _read_rows
from src.modules.sales import errors


def read_rows(data: bytes, extension: str) -> tuple[Literal["csv", "xlsx"], Table]:
    return _read_rows(data, extension, errors, workbook_loader=load_workbook)
