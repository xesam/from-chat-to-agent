"""Small date-related utility module used by the v9 coding-agent demo."""


def is_leap_year(year: int) -> bool:
    """Return whether a year is a leap year."""
    return year % 4 == 0 and year % 100 != 0


def days_in_year(year: int) -> int:
    """Return the number of days in a year."""
    return 366 if is_leap_year(year) else 365
