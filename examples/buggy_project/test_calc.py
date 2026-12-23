"""Tests for calc.py. Run with: python test_calc.py"""

from calc import is_leap_year, days_in_year


def test_is_leap_year():
    assert is_leap_year(2024) is True, "2024 is divisible by 4 and is a leap year"
    assert is_leap_year(2023) is False, "2023 is not divisible by 4 and is not a leap year"
    assert is_leap_year(1900) is False, "1900 is divisible by 100 but not by 400 and is not a leap year"
    assert is_leap_year(2000) is True, "2000 is divisible by 400 and is a leap year"


def test_days_in_year():
    assert days_in_year(2024) == 366
    assert days_in_year(2023) == 365


if __name__ == "__main__":
    test_is_leap_year()
    test_days_in_year()
    print("All tests passed")
