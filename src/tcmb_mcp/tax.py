"""KDV ve gelir vergisi stopajı hesapları.

Tüm hesaplar ``Decimal`` ile yapılır ve kuruşa (2 hane) yarım-yukarı yuvarlanır.
Oranlar mevzuatla değişebilir; kullanmadan önce güncel oranları doğrulayın.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

CENT = Decimal("0.01")

# Temmuz 2023'ten beri geçerli KDV oranları (%)
VAT_RATES: tuple[Decimal, ...] = (Decimal("1"), Decimal("10"), Decimal("20"))

# GVK 94. madde kapsamında sık kullanılan stopaj oranları (%)
WITHHOLDING_RATES: dict[str, Decimal] = {
    "serbest_meslek": Decimal("20"),
    "kira": Decimal("20"),
    "telif": Decimal("17"),
}

# KDV tevkifatında kullanılan oranlar (pay/10)
VAT_WITHHOLDING_RATIOS = ("2/10", "3/10", "4/10", "5/10", "7/10", "9/10", "10/10")


def to_decimal(value: object, field: str = "tutar") -> Decimal:
    if isinstance(value, Decimal):
        result = value
    else:
        try:
            result = Decimal(str(value).replace(",", "."))
        except InvalidOperation:
            raise ValueError(f"{field} sayı olmalı: {value!r}") from None
    if not result.is_finite():
        raise ValueError(f"{field} sonlu bir sayı olmalı")
    return result


def money(value: Decimal) -> Decimal:
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


def _as_strings(obj) -> dict:
    return {k: (str(v) if isinstance(v, Decimal) else v) for k, v in asdict(obj).items()}


@dataclass(frozen=True)
class VatResult:
    rate: Decimal
    net: Decimal
    vat: Decimal
    gross: Decimal

    def to_dict(self) -> dict:
        return _as_strings(self)


def calculate_vat(amount, rate=20, includes_vat: bool = False, allow_custom_rate: bool = False) -> VatResult:
    """KDV hesaplar.

    ``includes_vat=False``: ``amount`` KDV hariç tutardır, üzerine KDV eklenir.
    ``includes_vat=True``: ``amount`` KDV dahil tutardır, içinden KDV ayrılır.
    """
    amount = to_decimal(amount)
    rate = to_decimal(rate, "oran")
    if amount < 0:
        raise ValueError("Tutar negatif olamaz")
    if not allow_custom_rate and rate not in VAT_RATES:
        raise ValueError(f"Geçersiz KDV oranı: %{rate}. Geçerli oranlar: %1, %10, %20")
    if rate < 0 or rate > 100:
        raise ValueError("Oran 0 ile 100 arasında olmalı")

    if includes_vat:
        gross = money(amount)
        net = money(amount / (1 + rate / 100))
        vat = gross - net
    else:
        net = money(amount)
        vat = money(amount * rate / 100)
        gross = net + vat
    return VatResult(rate=rate, net=net, vat=vat, gross=gross)


@dataclass(frozen=True)
class VatWithholdingResult:
    rate: Decimal
    ratio: str
    net: Decimal
    vat: Decimal
    withheld_vat: Decimal
    seller_vat: Decimal
    payable_to_seller: Decimal

    def to_dict(self) -> dict:
        return _as_strings(self)


def calculate_vat_withholding(net_amount, rate=20, ratio: str = "5/10") -> VatWithholdingResult:
    """KDV tevkifatı: hesaplanan KDV'nin ``ratio`` kadarını alıcı vergi dairesine öder."""
    if ratio not in VAT_WITHHOLDING_RATIOS:
        raise ValueError(f"Geçersiz tevkifat oranı: {ratio}. Geçerli oranlar: {', '.join(VAT_WITHHOLDING_RATIOS)}")
    base = calculate_vat(net_amount, rate)
    numerator, denominator = (Decimal(x) for x in ratio.split("/"))
    withheld = money(base.vat * numerator / denominator)
    seller_vat = base.vat - withheld
    return VatWithholdingResult(
        rate=base.rate,
        ratio=ratio,
        net=base.net,
        vat=base.vat,
        withheld_vat=withheld,
        seller_vat=seller_vat,
        payable_to_seller=base.net + seller_vat,
    )


@dataclass(frozen=True)
class WithholdingResult:
    income_type: str
    rate: Decimal
    gross: Decimal
    withholding: Decimal
    net: Decimal
    vat_rate: Decimal | None
    vat: Decimal
    total_payable: Decimal

    def to_dict(self) -> dict:
        return _as_strings(self)


def resolve_withholding_rate(income_type: str | None, rate=None) -> tuple[str, Decimal]:
    if rate is not None:
        rate = to_decimal(rate, "oran")
        if rate < 0 or rate >= 100:
            raise ValueError("Stopaj oranı 0 ile 100 arasında olmalı")
        return income_type or "ozel", rate
    if income_type is None:
        raise ValueError("Gelir türü ya da oran verilmeli")
    try:
        return income_type, WITHHOLDING_RATES[income_type]
    except KeyError:
        raise ValueError(
            f"Bilinmeyen gelir türü: {income_type}. Geçerli türler: {', '.join(WITHHOLDING_RATES)}"
        ) from None


def calculate_withholding(
    amount,
    income_type: str | None = "serbest_meslek",
    rate=None,
    amount_is_net: bool = False,
    vat_rate=None,
) -> WithholdingResult:
    """Gelir vergisi stopajı hesaplar (ör. serbest meslek makbuzu).

    ``amount_is_net=True`` ise verilen tutar ele geçecek net tutardır ve brüte çevrilir.
    ``vat_rate`` verilirse KDV brüt tutar üzerinden hesaplanıp tahsil edilecek toplama eklenir.
    """
    amount = to_decimal(amount)
    if amount < 0:
        raise ValueError("Tutar negatif olamaz")
    income_type, rate = resolve_withholding_rate(income_type, rate)

    if amount_is_net:
        gross = money(amount / (1 - rate / 100))
    else:
        gross = money(amount)
    withholding = money(gross * rate / 100)
    net = gross - withholding

    vat = Decimal("0.00")
    vat_rate_dec = None
    if vat_rate is not None:
        vat_rate_dec = to_decimal(vat_rate, "KDV oranı")
        vat = calculate_vat(gross, vat_rate_dec).vat
    return WithholdingResult(
        income_type=income_type,
        rate=rate,
        gross=gross,
        withholding=withholding,
        net=net,
        vat_rate=vat_rate_dec,
        vat=vat,
        total_payable=net + vat,
    )
