class BonusError(ValueError):
    pass


def earned(total_kopecks: int, bonus_paid: int) -> int:
    cash_kopecks = total_kopecks - bonus_paid * 100
    return cash_kopecks * 5 // 10_000


def check_redemption(total_kopecks: int, amount: int, balance: int) -> None:
    pass
