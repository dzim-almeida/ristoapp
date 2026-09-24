from pydantic import BaseModel

from src.core.schemas import (
    ErrorBody,
    ErrorResponse,
    PaginatedResponse,
    PaginationParams,
    SuccessResponse,
)


class Item(BaseModel):
    name: str


def test_success_response_wraps_data_in_envelope() -> None:
    """Spec CORE-01 · case 01."""
    response = SuccessResponse[Item](data=Item(name="Flour"))

    assert response.model_dump(mode="json") == {"success": True, "data": {"name": "Flour"}}


def test_paginated_response_build_computes_total_pages() -> None:
    """Spec CORE-01 · case 02."""
    params = PaginationParams(page=1, page_size=20)

    response = PaginatedResponse[Item].build([Item(name="Flour")], 57, params)

    assert response.model_dump(mode="json") == {
        "success": True,
        "data": [{"name": "Flour"}],
        "meta": {"page": 1, "page_size": 20, "total_items": 57, "total_pages": 3},
    }


def test_paginated_response_build_returns_zero_pages_when_empty() -> None:
    """Spec CORE-01 · case 03."""
    response = PaginatedResponse[Item].build([], 0, PaginationParams())

    assert response.data == []
    assert response.meta.total_pages == 0


def test_pagination_params_offset_skips_previous_pages() -> None:
    """Spec CORE-01 · case 04."""
    assert PaginationParams(page=3, page_size=20).offset == 40


def test_pagination_params_defaults() -> None:
    params = PaginationParams()

    assert (params.page, params.page_size, params.offset) == (1, 20, 0)


def test_error_response_defaults_to_empty_details() -> None:
    """Spec CORE-01 · case 05."""
    response = ErrorResponse(error=ErrorBody(code="X", message="msg"))

    assert response.model_dump(mode="json") == {
        "success": False,
        "error": {"code": "X", "message": "msg", "field": None, "details": []},
    }
