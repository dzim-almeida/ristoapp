"""GET /dashboard/items: the items behind a group of the CMV (Dashboard 03 §5)."""

import uuid
from enum import StrEnum

from src.core.schemas import PaginationParams
from src.modules.dashboard.schemas.cmv import FlowOut, GroupRefOut
from src.modules.dashboard.schemas.common import PeriodQuery, RefOut, SearchText


class ItemsSort(StrEnum):
    CMV_DESC = "-cmv"
    CMV = "cmv"
    CLOSING_DESC = "-closing_value"
    PURCHASES_DESC = "-purchases_value"
    NAME = "name"


class ItemsQuery(PeriodQuery, PaginationParams):
    """Filters of GET /items. FastAPI takes a single query model, so it carries the period and the page too."""

    search: SearchText = None
    group_id: uuid.UUID | None = None  # one of groups.rows
    sort: ItemsSort = ItemsSort.CMV_DESC


class ItemRowOut(FlowOut):
    item: RefOut  # the stock item
    group: GroupRefOut
