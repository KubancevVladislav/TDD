import pytest

from bonus.rules import BonusError, check_redemption, earned


@pytest.mark.parametrize(
    "total_kopecks, bonus_paid, expected",
    [
        (100_000, 0, 50),
        (100_000, 300, 35),
        (1_999, 0, 0),
        (2_000, 0, 1),
        (2_001, 0, 1),
    ],
)
def test_earned_only_on_cash_part(total_kopecks, bonus_paid, expected):
    assert earned(total_kopecks, bonus_paid) == expected


@pytest.mark.parametrize(
    "total_kopecks, amount, balance, error",
    [
        (100_000, 0, 400, "INVALID_AMOUNT"),
        (100_000, -1, 400, "INVALID_AMOUNT"),
        (100_000, 301, 400, "ORDER_LIMIT"),
        (99_999, 300, 400, "ORDER_LIMIT"),
        (100_000, 10, 9, "LOW_BALANCE"),
    ],
)
def test_invalid_redemption(total_kopecks, amount, balance, error):
    with pytest.raises(BonusError, match=error):
        check_redemption(total_kopecks, amount, balance)


def test_can_spend_entire_balance_at_limit():
    check_redemption(total_kopecks=100_000, amount=300, balance=300)
