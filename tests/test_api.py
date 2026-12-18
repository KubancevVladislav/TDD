from unittest.mock import Mock

import pytest

from bonus.api import create_app
from bonus.orders import Order


@pytest.fixture
def orders():
    data = {
        "first": Order("alice", 100_000, 300, "PAID"),
        "next": Order("alice", 10_000, 0, "CREATED"),
    }
    return Mock(side_effect=data.__getitem__)


@pytest.fixture
def client(tmp_path, orders):
    app = create_app(tmp_path / "test.sqlite", orders)
    app.testing = True
    return app.test_client()


ACCRUAL = {"operationId": "a1", "orderId": "first"}


def test_balance_changes_only_for_order_owner(client):
    assert client.get("/balances/alice").json == {"balance": 0}
    response = client.post("/accruals", json=ACCRUAL)

    assert response.status_code == 200
    assert response.json == {"delta": 35, "balance": 35}
    assert client.get("/balances/alice").json == {"balance": 35}
    assert client.get("/balances/bob").json == {"balance": 0}


def test_unpaid_order_earns_nothing(client):
    request = {"operationId": "a2", "orderId": "next"}
    response = client.post("/accruals", json=request)

    assert response.status_code == 409
    assert response.json == {"error": "INVALID_STATUS"}
    assert client.get("/balances/alice").json == {"balance": 0}
