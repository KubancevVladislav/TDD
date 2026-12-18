class BonusError(ValueError):
    pass


def earned(total_kopecks: int, bonus_paid: int) -> int:
    cash_kopecks = total_kopecks - bonus_paid * 100
    return cash_kopecks * 5 // 10_000


def check_redemption(total_kopecks: int, amount: int, balance: int) -> None:
    if amount <= 0:
        raise BonusError("INVALID_AMOUNT")
    if amount > total_kopecks * 30 // 10_000:
        raise BonusError("ORDER_LIMIT")
    if amount > balance:
        raise BonusError("LOW_BALANCE")
