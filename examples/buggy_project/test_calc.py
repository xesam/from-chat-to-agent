"""calc.py 的测试。运行方式：python test_calc.py"""

from calc import is_leap_year, days_in_year


def test_is_leap_year():
    assert is_leap_year(2024) is True, "2024 能被 4 整除，是闰年"
    assert is_leap_year(2023) is False, "2023 不能被 4 整除，不是闰年"
    assert is_leap_year(1900) is False, "1900 能被 100 整除但不能被 400 整除，不是闰年"
    assert is_leap_year(2000) is True, "2000 能被 400 整除，是闰年"


def test_days_in_year():
    assert days_in_year(2024) == 366
    assert days_in_year(2023) == 365


if __name__ == "__main__":
    test_is_leap_year()
    test_days_in_year()
    print("全部测试通过")
