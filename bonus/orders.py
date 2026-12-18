from dataclasses import dataclass


@dataclass(frozen=True)
class Order:
    user_id: str
    total_kopecks: int
    bonus_paid: int
    status: str
