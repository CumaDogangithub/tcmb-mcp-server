from datetime import date

import pytest

from tcmb_mcp.business_days import (
    add_business_days,
    business_days_between,
    is_business_day,
    next_business_day,
)
from tcmb_mcp.holidays import (
    UnsupportedYearError,
    half_day_on,
    holiday_on,
    holidays_for_year,
    supported_years,
)


def test_fixed_holidays_present():
    names = {h.date: h.name for h in holidays_for_year(2026)}
    assert names[date(2026, 4, 23)] == "Ulusal Egemenlik ve Çocuk Bayramı"
    assert names[date(2026, 10, 29)] == "Cumhuriyet Bayramı"
    assert names[date(2026, 7, 15)].startswith("Demokrasi")


def test_religious_holidays_2026():
    holidays = holidays_for_year(2026, include_half_days=False)
    ramazan = [h.date for h in holidays if h.name.startswith("Ramazan")]
    kurban = [h.date for h in holidays if h.name.startswith("Kurban")]
    assert ramazan == [date(2026, 3, 20), date(2026, 3, 21), date(2026, 3, 22)]
    assert kurban == [date(2026, 5, 27), date(2026, 5, 28), date(2026, 5, 29), date(2026, 5, 30)]


def test_half_days():
    assert half_day_on(date(2026, 3, 19)).name == "Ramazan Bayramı Arifesi"
    assert half_day_on(date(2026, 10, 28)).half_day
    assert holiday_on(date(2026, 10, 28)) is None


def test_holiday_count_2027():
    full = holidays_for_year(2027, include_half_days=False)
    assert len(full) == 7 + 3 + 4


def test_unsupported_year():
    with pytest.raises(UnsupportedYearError):
        holidays_for_year(2031)
    assert len(holidays_for_year(2031, strict=False)) == 8
    assert 2026 in supported_years()


def test_weekday_names_are_turkish():
    assert holidays_for_year(2026)[0].to_dict()["weekday"] == "Perşembe"


@pytest.mark.parametrize(
    "day, expected",
    [
        (date(2026, 12, 11), True),  # Cuma
        (date(2026, 12, 12), False),  # Cumartesi
        (date(2026, 10, 29), False),  # Cumhuriyet Bayramı
        (date(2026, 10, 28), True),  # arife, yarım gün
        (date(2026, 5, 27), False),  # Kurban Bayramı
    ],
)
def test_is_business_day(day, expected):
    assert is_business_day(day) is expected


def test_next_business_day_skips_bayram():
    # 26 Mayıs 2026 arife (iş günü); 27-30 bayram, 31 Pazar -> 1 Haziran
    assert next_business_day(date(2026, 5, 26)) == date(2026, 6, 1)


def test_add_business_days_forward_and_back():
    assert add_business_days(date(2026, 12, 11), 1) == date(2026, 12, 14)
    assert add_business_days(date(2026, 12, 14), -1) == date(2026, 12, 11)
    assert add_business_days(date(2026, 12, 12), 0) == date(2026, 12, 14)


def test_business_days_between():
    assert business_days_between(date(2026, 12, 7), date(2026, 12, 14)) == 5
    assert business_days_between(date(2026, 12, 14), date(2026, 12, 7)) == -5
    # Ekim 2026: 22 hafta içi gün, 29 Ekim Perşembe tatil
    assert business_days_between(date(2026, 10, 1), date(2026, 11, 1)) == 21
