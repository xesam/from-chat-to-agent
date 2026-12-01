"""v9 演示用的小项目：日期相关的工具函数。"""


def is_leap_year(year: int) -> bool:
    """判断是否为闰年：能被 4 整除且不能被 100 整除，或者能被 400 整除。"""
    return year % 4 == 0 and year % 100 != 0


def days_in_year(year: int) -> int:
    """返回某一年的天数"""
    return 366 if is_leap_year(year) else 365
