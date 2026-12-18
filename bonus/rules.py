KOPECKS_PER_BONUS = 100


class BonusError(ValueError):
    pass


def whole_bonuses(kopecks: int, percent: int) -> int:
    return kopecks * percent // 100 // KOPECKS_PER_BONUS


def earned(total_kopecks: int, bonus_paid: int) -> int:
    cash_kopecks = total_kopecks - bonus_paid * KOPECKS_PER_BONUS
    return whole_bonuses(cash_kopecks, 5)


def check_redemption(total_kopecks: int, amount: int, balance: int) -> None:
    if amount <= 0:
        raise BonusError("INVALID_AMOUNT")
    if amount > whole_bonuses(total_kopecks, 30):
        raise BonusError("ORDER_LIMIT")
    if amount > balance:
        raise BonusError("LOW_BALANCE")
