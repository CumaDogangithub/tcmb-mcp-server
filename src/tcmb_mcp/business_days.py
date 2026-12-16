"""İş günü hesapları (hafta sonu + tam gün resmi tatiller hariç)."""

from __future__ import annotations

from datetime import date, timedelta

from .holidays import holiday_on


def is_business_day(day: date, strict: bool = True) -> bool:
    """Hafta içi ve tam gün resmi tatil değilse iş günüdür.

    Arifeler (yarım gün) iş günü sayılır.
    """
    if day.weekday() >= 5:
        return False
    return holiday_on(day, strict=strict) is None


def next_business_day(day: date, strict: bool = True) -> date:
    current = day + timedelta(days=1)
    while not is_business_day(current, strict):
        current += timedelta(days=1)
    return current


def previous_business_day(day: date, strict: bool = True) -> date:
    current = day - timedelta(days=1)
    while not is_business_day(current, strict):
        current -= timedelta(days=1)
    return current


def add_business_days(day: date, n: int, strict: bool = True) -> date:
    """``day`` tarihine ``n`` iş günü ekler (n negatifse geri gider).

    n = 0 ise ve gün iş günü değilse sonraki iş günü döner.
    """
    if n == 0:
        return day if is_business_day(day, strict) else next_business_day(day, strict)
    step = next_business_day if n > 0 else previous_business_day
    current = day
    for _ in range(abs(n)):
        current = step(current, strict)
    return current


def business_days_between(start: date, end: date, strict: bool = True) -> int:
    """[start, end) aralığındaki iş günü sayısı. ``end < start`` ise negatif döner."""
    if end < start:
        return -business_days_between(end, start, strict)
    count = 0
    current = start
    while current < end:
        if is_business_day(current, strict):
            count += 1
        current += timedelta(days=1)
    return count
