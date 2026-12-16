"""Türkiye resmi tatilleri."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

# (ay, gün, ad) — her yıl aynı tarihe denk gelen ulusal bayram ve genel tatiller
FIXED_HOLIDAYS: tuple[tuple[int, int, str], ...] = (
    (1, 1, "Yılbaşı"),
    (4, 23, "Ulusal Egemenlik ve Çocuk Bayramı"),
    (5, 1, "Emek ve Dayanışma Günü"),
    (5, 19, "Atatürk'ü Anma, Gençlik ve Spor Bayramı"),
    (7, 15, "Demokrasi ve Millî Birlik Günü"),
    (8, 30, "Zafer Bayramı"),
    (10, 29, "Cumhuriyet Bayramı"),
)


TR_WEEKDAYS = ("Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar")


@dataclass(frozen=True)
class Holiday:
    date: date
    name: str
    half_day: bool = False

    def to_dict(self) -> dict:
        return {
            "date": self.date.isoformat(),
            "name": self.name,
            "half_day": self.half_day,
            "weekday": TR_WEEKDAYS[self.date.weekday()],
        }


def fixed_holidays(year: int, include_half_days: bool = True) -> list[Holiday]:
    result = [Holiday(date(year, m, d), name) for m, d, name in FIXED_HOLIDAYS]
    if include_half_days:
        # 28 Ekim öğleden sonra resmi tatildir
        result.append(Holiday(date(year, 10, 28), "Cumhuriyet Bayramı Arifesi", half_day=True))
    return sorted(result, key=lambda h: h.date)
