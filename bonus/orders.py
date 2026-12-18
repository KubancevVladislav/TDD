import re
from dataclasses import dataclass


@dataclass(frozen=True)
class Order:
    user_id: str
    total_kopecks: int
    bonus_paid: int
    status: str


def valid_id(value) -> bool:
    return isinstance(value, str) and bool(re.fullmatch(r"[a-zA-Z0-9_-]{1,64}", value))
