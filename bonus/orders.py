import re
from dataclasses import dataclass

import requests

from .rules import whole_bonuses


@dataclass(frozen=True)
class Order:
    user_id: str
    total_kopecks: int
    bonus_paid: int
    status: str


def valid_id(value) -> bool:
    return isinstance(value, str) and bool(
        re.fullmatch(r"[a-zA-Z0-9_-]{1,64}", value)
    )


class OrderServiceError(Exception):
    pass


def fetch_order(base_url: str, order_id: str) -> Order:
    try:
        response = requests.get(f"{base_url}/orders/{order_id}", timeout=2)
    except requests.Timeout as error:
        raise OrderServiceError("ORDER_TIMEOUT") from error
    except requests.RequestException as error:
        raise OrderServiceError("ORDER_UNAVAILABLE") from error

    if response.status_code == 404:
        raise OrderServiceError("ORDER_NOT_FOUND")
    if response.status_code != 200:
        raise OrderServiceError("ORDER_UNAVAILABLE")

    try:
        data = response.json()
    except ValueError as error:
        raise OrderServiceError("INVALID_ORDER") from error

    return parse_order(data, order_id)


def parse_order(data, order_id: str) -> Order:
    if not isinstance(data, dict) or data.get("orderId") != order_id:
        raise OrderServiceError("INVALID_ORDER")

    user = data.get("userId")
    total = data.get("totalKopecks")
    paid = data.get("bonusPaid")
    status = data.get("status")
    if not valid_id(user) or status not in ("CREATED", "PAID", "REFUNDED"):
        raise OrderServiceError("INVALID_ORDER")
    if type(total) is not int or not 0 <= total <= 2**63 - 1:
        raise OrderServiceError("INVALID_ORDER")
    if type(paid) is not int or not 0 <= paid <= whole_bonuses(total, 30):
        raise OrderServiceError("INVALID_ORDER")
    if status == "CREATED" and paid != 0:
        raise OrderServiceError("INVALID_ORDER")
    return Order(user, total, paid, status)
