from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from threading import Thread

import pytest
import requests
from werkzeug.serving import make_server

from bonus.__main__ import build_app
from demo_orders import create_store

CREDIT = {"orderId": "first", "operationId": "c1"}
DEBIT = {"orderId": "next", "operationId": "d1", "amount": 40}
REFUND = {"orderId": "first", "operationId": "f1"}


@contextmanager
def serve(app):
    server = make_server("127.0.0.1", 0, app, threaded=True)
    thread = Thread(target=server.serve_forever, args=(0.05,))
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_port}"
    finally:
        server.shutdown()
        thread.join()
        server.server_close()


@pytest.fixture
def store():
    return create_store()


@pytest.fixture
def orders_url(store):
    with serve(store) as url:
        yield url


@pytest.fixture
def api(database, orders_url):
    with serve(build_app(database, orders_url)) as url:
        yield url


def submit(api, path, data):
    return requests.post(f"{api}/{path}", json=data, timeout=5)


def balance(api):
    response = requests.get(f"{api}/balances/alice", timeout=5)
    response.raise_for_status()
    return response.json()["balance"]


def test_purchase_redemption_and_refund(api, orders_url):
    assert submit(api, "accruals", CREDIT).json()["delta"] == 50
    assert submit(api, "redemptions", DEBIT).json()["delta"] == -40
    assert balance(api) == 10

    url = f"{orders_url}/orders/first/refund"
    requests.post(url, timeout=5).raise_for_status()
    receipt = submit(api, "refunds", REFUND)
    assert receipt.json() == {"balance": -40, "delta": -50}
    assert submit(api, "refunds", REFUND).json() == receipt.json()
    other = {**REFUND, "operationId": "f2"}
    assert submit(api, "refunds", other).status_code == 409
    assert balance(api) == -40


def test_restart_keeps_balance_and_operation_ids(database, orders_url):
    with serve(build_app(database, orders_url)) as api:
        assert submit(api, "accruals", CREDIT).status_code == 200
        assert submit(api, "redemptions", DEBIT).status_code == 200

    with serve(build_app(database, orders_url)) as api:
        assert balance(api) == 10
        assert submit(api, "accruals", CREDIT).json()["balance"] == 50
        assert submit(api, "redemptions", DEBIT).json()["balance"] == 10
        assert balance(api) == 10


def test_parallel_requests_credit_once(api):
    with ThreadPoolExecutor(max_workers=4) as pool:
        calls = [
            pool.submit(submit, api, "accruals", CREDIT) for _ in range(4)
        ]
        for call in calls:
            assert call.result().json() == {"delta": 50, "balance": 50}
    assert balance(api) == 50


def test_retry_after_provider_failure(database, store):
    original = store.view_functions["get_order"]
    store.view_functions["get_order"] = lambda order_id: ({}, 503)

    with serve(store) as url, serve(build_app(database, url)) as api:
        failure = submit(api, "accruals", CREDIT)
        assert failure.status_code == 502
        assert failure.json() == {"error": "ORDER_UNAVAILABLE"}
        assert balance(api) == 0

        store.view_functions["get_order"] = original
        assert submit(api, "accruals", CREDIT).status_code == 200
        assert balance(api) == 50


def test_missing_order_does_not_change_balance(api):
    data = {**CREDIT, "orderId": "missing"}
    response = submit(api, "accruals", data)
    assert response.status_code == 404
    assert response.json() == {"error": "ORDER_NOT_FOUND"}
    assert balance(api) == 0
