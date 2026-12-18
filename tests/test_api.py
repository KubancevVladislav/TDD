from unittest.mock import Mock

import pytest

from bonus.api import create_app
from bonus.orders import Order

ACCRUAL = {"operationId": "a1", "orderId": "first"}
REDEMPTION = {"operationId": "r1", "orderId": "next", "amount": 30}


@pytest.fixture
def orders():
    data = {
        "first": Order("alice", 100_000, 300, "PAID"),
        "next": Order("alice", 10_000, 0, "CREATED"),
    }
    return Mock(side_effect=data.__getitem__)


@pytest.fixture
def client(database, orders):
    app = create_app(database, orders)
    app.testing = True
    return app.test_client()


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


def test_redeem_at_limit(client):
    client.post("/accruals", json=ACCRUAL)
    response = client.post("/redemptions", json=REDEMPTION)

    assert response.status_code == 200
    assert response.json == {"delta": -30, "balance": 5}
    assert client.get("/balances/alice").json == {"balance": 5}


def test_cannot_spend_more_than_balance(client):
    response = client.post("/redemptions", json=REDEMPTION)

    assert response.status_code == 409
    assert response.json == {"error": "LOW_BALANCE"}
    assert client.get("/balances/alice").json == {"balance": 0}


@pytest.mark.parametrize("amount", [0, -1, 1.5, True, "2", None])
def test_bad_amount_is_rejected(client, amount):
    data = {**REDEMPTION, "amount": amount}
    response = client.post("/redemptions", json=data)
    assert response.status_code == 400
    assert response.json == {"error": "INVALID_AMOUNT"}


@pytest.mark.parametrize(
    "data",
    [
        {},
        {**ACCRUAL, "orderId": "../bad"},
        {**ACCRUAL, "operationId": ""},
        {**ACCRUAL, "totalKopecks": 999_999},
        {**ACCRUAL, "userId": "bob"},
    ],
)
def test_invalid_request_never_reaches_order_service(client, orders, data):
    response = client.post("/accruals", json=data)
    assert response.status_code == 400
    orders.assert_not_called()


def test_refund_reverses_original_credit(client, orders):
    client.post("/accruals", json=ACCRUAL)
    client.post("/redemptions", json=REDEMPTION)
    orders.side_effect = None
    orders.return_value = Order("alice", 100_000, 300, "REFUNDED")

    data = {"operationId": "f1", "orderId": "first"}
    response = client.post("/refunds", json=data)

    assert response.status_code == 200
    assert response.json == {"delta": -35, "balance": -30}
    assert client.get("/balances/alice").json == {"balance": -30}


def test_refund_without_credit_is_rejected(client, orders):
    orders.side_effect = None
    orders.return_value = Order("alice", 100_000, 0, "REFUNDED")

    data = {"operationId": "f2", "orderId": "first"}
    response = client.post("/refunds", json=data)
    assert response.status_code == 409
    assert response.json == {"error": "NO_ACCRUAL"}


def test_repeat_after_redemption_returns_original_receipt(client, orders):
    credit = client.post("/accruals", json=ACCRUAL)
    debit = client.post("/redemptions", json=REDEMPTION)
    orders.reset_mock()

    assert client.post("/accruals", json=ACCRUAL).json == credit.json
    assert client.post("/redemptions", json=REDEMPTION).json == debit.json
    assert client.get("/balances/alice").json == {"balance": 5}
    orders.assert_not_called()


def test_operation_id_cannot_be_reused_with_new_amount(client):
    client.post("/accruals", json=ACCRUAL)
    client.post("/redemptions", json=REDEMPTION)

    response = client.post("/redemptions", json={**REDEMPTION, "amount": 1})
    assert response.status_code == 409
    assert response.json == {"error": "OPERATION_CONFLICT"}
    assert client.get("/balances/alice").json == {"balance": 5}


def test_cannot_credit_order_twice_with_different_ids(client):
    client.post("/accruals", json=ACCRUAL)
    response = client.post("/accruals", json={**ACCRUAL, "operationId": "a2"})
    assert response.status_code == 409
    assert response.json == {"error": "ALREADY_PROCESSED"}
    assert client.get("/balances/alice").json == {"balance": 35}


def test_failed_attempt_does_not_use_up_id(client):
    assert client.post("/redemptions", json=REDEMPTION).status_code == 409
    client.post("/accruals", json=ACCRUAL)
    assert client.post("/redemptions", json=REDEMPTION).json["balance"] == 5


def test_second_redemption_for_same_order_is_rejected(client):
    client.post("/accruals", json=ACCRUAL)
    data = {**REDEMPTION, "amount": 10}
    assert client.post("/redemptions", json=data).status_code == 200
    data["operationId"] = "r2"

    response = client.post("/redemptions", json=data)
    assert response.status_code == 409
    assert response.json == {"error": "ALREADY_PROCESSED"}
    assert client.get("/balances/alice").json == {"balance": 25}


def test_order_limit_is_checked_before_debit(client):
    client.post("/accruals", json=ACCRUAL)
    data = {**REDEMPTION, "amount": 31}
    response = client.post("/redemptions", json=data)

    assert response.status_code == 409
    assert response.json == {"error": "ORDER_LIMIT"}
    assert client.get("/balances/alice").json == {"balance": 35}
