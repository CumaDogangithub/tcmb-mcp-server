"""TCMB ``today.xml`` / arşiv XML dosyalarını ayrıştırır."""

from __future__ import annotations

import xml.etree.ElementTree as ET
from datetime import datetime
from decimal import Decimal, InvalidOperation

from .models import Bulletin, CurrencyRate


class BulletinParseError(ValueError):
    """XML beklenen TCMB biçiminde değil."""


def _decimal(text: str | None) -> Decimal | None:
    if text is None:
        return None
    text = text.strip()
    if not text:
        return None
    try:
        return Decimal(text)
    except InvalidOperation as exc:
        raise BulletinParseError(f"Sayıya çevrilemedi: {text!r}") from exc


def parse_bulletin(xml_data: bytes | str) -> Bulletin:
    try:
        root = ET.fromstring(xml_data)
    except ET.ParseError as exc:
        raise BulletinParseError(f"XML okunamadı: {exc}") from exc

    if root.tag != "Tarih_Date":
        raise BulletinParseError(f"Beklenmeyen kök etiket: {root.tag}")

    raw_date = root.get("Tarih")
    if not raw_date:
        raise BulletinParseError("Bülten tarihi (Tarih) eksik")
    try:
        bulletin_date = datetime.strptime(raw_date, "%d.%m.%Y").date()
    except ValueError as exc:
        raise BulletinParseError(f"Tarih biçimi hatalı: {raw_date}") from exc

    rates: dict[str, CurrencyRate] = {}
    for node in root.findall("Currency"):
        code = (node.get("CurrencyCode") or node.get("Kod") or "").upper()
        if not code:
            continue
        unit_text = (node.findtext("Unit") or "1").strip()
        try:
            unit = int(unit_text)
        except ValueError as exc:
            raise BulletinParseError(f"{code} için birim hatalı: {unit_text}") from exc
        rates[code] = CurrencyRate(
            code=code,
            name=(node.findtext("Isim") or "").strip(),
            unit=unit,
            forex_buying=_decimal(node.findtext("ForexBuying")),
            forex_selling=_decimal(node.findtext("ForexSelling")),
            banknote_buying=_decimal(node.findtext("BanknoteBuying")),
            banknote_selling=_decimal(node.findtext("BanknoteSelling")),
        )

    return Bulletin(date=bulletin_date, bulletin_no=root.get("Bulten_No", ""), rates=rates)
