"""TCMB kur bülteni için veri modelleri."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal

RATE_FIELDS = ("forex_buying", "forex_selling", "banknote_buying", "banknote_selling")


@dataclass(frozen=True)
class CurrencyRate:
    """Bir para biriminin bültendeki kurları.

    TCMB bazı para birimlerini 100 birim üzerinden yayımlar (ör. JPY).
    Bu yüzden ``unit`` alanı tutulur ve birim başı kur ``per_unit`` ile alınır.
    """

    code: str
    name: str
    unit: int
    forex_buying: Decimal | None = None
    forex_selling: Decimal | None = None
    banknote_buying: Decimal | None = None
    banknote_selling: Decimal | None = None

    def per_unit(self, rate_type: str = "forex_selling") -> Decimal | None:
        if rate_type not in RATE_FIELDS:
            raise ValueError(
                f"Geçersiz kur tipi: {rate_type}. Geçerli tipler: {', '.join(RATE_FIELDS)}"
            )
        value = getattr(self, rate_type)
        if value is None:
            return None
        return value / Decimal(self.unit)

    def to_dict(self) -> dict:
        return {
            "code": self.code,
            "name": self.name,
            "unit": self.unit,
            **{f: (str(getattr(self, f)) if getattr(self, f) is not None else None) for f in RATE_FIELDS},
        }


@dataclass(frozen=True)
class Bulletin:
    """Bir günün TCMB gösterge niteliğindeki kur bülteni."""

    date: date
    bulletin_no: str
    rates: dict[str, CurrencyRate] = field(default_factory=dict)

    def get(self, code: str) -> CurrencyRate:
        code = code.upper()
        try:
            return self.rates[code]
        except KeyError:
            raise KeyError(f"{code} bu bültende yok ({self.date.isoformat()})") from None

    @property
    def codes(self) -> list[str]:
        return sorted(self.rates)
