import pytest

from bonus.rules import earned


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
