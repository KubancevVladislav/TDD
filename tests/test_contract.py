from unittest.mock import Mock

import pytest
import requests

from bonus.orders import Order, OrderServiceError, fetch_order

URL = "http://orders.test"
PAID = {
    "orderId": "first",
    "userId": "alice",
    "totalKopecks": 100_000,
    "bonusPaid": 300,
    "status": "PAID",
}


@pytest.fixture
def get(monkeypatch):
    mock = Mock()
    monkeypatch.setattr(requests, "get", mock)
    mock.return_value.status_code = 200
    mock.return_value.json.return_value = PAID.copy()
    return mock


def test_order_request_and_response(get):
    get.return_value.json.return_value["currency"] = "RUB"
    order = fetch_order(URL, "first")

    get.assert_called_once_with(
        "http://orders.test/orders/first", timeout=2
    )
    assert order == Order("alice", 100_000, 300, "PAID")


@pytest.mark.parametrize("field", PAID)
def test_missing_order_field(get, field):
    del get.return_value.json.return_value[field]
    with pytest.raises(OrderServiceError, match="INVALID_ORDER"):
        fetch_order(URL, "first")


@pytest.mark.parametrize(
    "change",
    [
        {"orderId": "other"},
        {"userId": ""},
        {"status": "UNKNOWN"},
        {"totalKopecks": "100000"},
        {"totalKopecks": -1},
        {"bonusPaid": True},
        {"bonusPaid": -1},
        {"bonusPaid": 301},
        {"status": "CREATED", "bonusPaid": 1},
    ],
)
def test_inconsistent_order(get, change):
    get.return_value.json.return_value.update(change)
    with pytest.raises(OrderServiceError, match="INVALID_ORDER"):
        fetch_order(URL, "first")


def test_invalid_json(get):
    get.return_value.json.side_effect = ValueError()
    with pytest.raises(OrderServiceError, match="INVALID_ORDER"):
        fetch_order(URL, "first")


@pytest.mark.parametrize(
    "status, error", [(404, "ORDER_NOT_FOUND"), (500, "ORDER_UNAVAILABLE")]
)
def test_provider_error(get, status, error):
    get.return_value.status_code = status
    with pytest.raises(OrderServiceError, match=error):
        fetch_order(URL, "first")


def test_timeout(get):
    get.side_effect = requests.Timeout()
    with pytest.raises(OrderServiceError, match="ORDER_TIMEOUT"):
        fetch_order(URL, "first")
