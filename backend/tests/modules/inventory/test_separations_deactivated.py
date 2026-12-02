"""The separation is deactivated in the app (Operational 09 rev. 2; count decision 101): no route
answers, while its files stay until the Stock-Count 22."""

import pytest

pytestmark = pytest.mark.anyio


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("GET", "/api/v1/inventory/separations"),
        ("GET", "/api/v1/inventory/separations/summary"),
        ("POST", "/api/v1/inventory/separations"),
        ("POST", "/api/v1/inventory/separations/returns"),
        ("POST", "/api/v1/inventory/separations/expired-losses"),
    ],
)
async def test_the_app_does_not_expose_the_separation(client, as_admin, method, path):
    response = await client.request(method, path, json={} if method == "POST" else None, headers=as_admin)

    assert response.status_code in (404, 405)
