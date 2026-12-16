"""Türkiye resmi tatilleri.

Sabit tarihli bayramlar her yıl hesaplanır. Ramazan ve Kurban bayramları
hicri takvime bağlı olduğu için Diyanet'in ilan ettiği tarihlerden oluşan
bir tablo kullanılır; tabloda olmayan yıllar için ``UnsupportedYearError``
fırlatılır (yalnızca sabit tatiller istenirse ``strict=False``).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta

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

# Bayramların 1. günleri (Diyanet takvimi). Arife bir önceki gündür.
RELIGIOUS_HOLIDAYS: dict[int, dict[str, date]] = {
    2024: {"ramazan": date(2024, 4, 10), "kurban": date(2024, 6, 16)},
    2025: {"ramazan": date(2025, 3, 30), "kurban": date(2025, 6, 6)},
    2026: {"ramazan": date(2026, 3, 20), "kurban": date(2026, 5, 27)},
    2027: {"ramazan": date(2027, 3, 9), "kurban": date(2027, 5, 16)},
}

FEAST_LENGTHS = {"ramazan": (3, "Ramazan Bayramı"), "kurban": (4, "Kurban Bayramı")}


class UnsupportedYearError(LookupError):
    """Dini bayram tarihleri tabloda olmayan bir yıl istendi."""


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


def supported_years() -> list[int]:
    return sorted(RELIGIOUS_HOLIDAYS)


def fixed_holidays(year: int, include_half_days: bool = True) -> list[Holiday]:
    result = [Holiday(date(year, m, d), name) for m, d, name in FIXED_HOLIDAYS]
    if include_half_days:
        # 28 Ekim öğleden sonra resmi tatildir
        result.append(Holiday(date(year, 10, 28), "Cumhuriyet Bayramı Arifesi", half_day=True))
    return sorted(result, key=lambda h: h.date)


def religious_holidays(year: int, include_half_days: bool = True) -> list[Holiday]:
    try:
        feasts = RELIGIOUS_HOLIDAYS[year]
    except KeyError:
        raise UnsupportedYearError(
            f"{year} için dini bayram tarihleri tanımlı değil. Desteklenen yıllar: "
            f"{', '.join(map(str, supported_years()))}"
        ) from None

    result: list[Holiday] = []
    for key, first_day in feasts.items():
        length, name = FEAST_LENGTHS[key]
        if include_half_days:
            result.append(Holiday(first_day - timedelta(days=1), f"{name} Arifesi", half_day=True))
        for i in range(length):
            result.append(Holiday(first_day + timedelta(days=i), f"{name} {i + 1}. Gün"))
    return result


def holidays_for_year(year: int, include_half_days: bool = True, strict: bool = True) -> list[Holiday]:
    """Yılın tüm resmi tatillerini tarih sırasıyla döndürür."""
    result = fixed_holidays(year, include_half_days)
    try:
        result += religious_holidays(year, include_half_days)
    except UnsupportedYearError:
        if strict:
            raise
    return sorted(result, key=lambda h: (h.date, h.half_day))


def holiday_on(day: date, strict: bool = True) -> Holiday | None:
    """Verilen gün tam gün resmi tatilse o tatili döndürür.

    Yarım günler (arifeler) iş günü sayıldığı için dönmez.
    Bir gün hem sabit hem dini bayrama denk gelebilir; ilk bulunan döner.
    """
    for holiday in holidays_for_year(day.year, include_half_days=False, strict=strict):
        if holiday.date == day:
            return holiday
    return None


def half_day_on(day: date, strict: bool = True) -> Holiday | None:
    for holiday in holidays_for_year(day.year, include_half_days=True, strict=strict):
        if holiday.date == day and holiday.half_day:
            return holiday
    return None
