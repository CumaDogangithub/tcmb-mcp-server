from datetime import date
from decimal import Decimal

import pytest

from tcmb_mcp.parser import BulletinParseError, parse_bulletin


def test_parses_header(bulletin_xml):
    bulletin = parse_bulletin(bulletin_xml)
    assert bulletin.date == date(2026, 12, 11)
    assert bulletin.bulletin_no == "2026/233"
    assert bulletin.codes == ["EUR", "GBP", "JPY", "USD", "XDR"]


def test_parses_rates_as_decimal(bulletin_xml):
    usd = parse_bulletin(bulletin_xml).get("usd")
    assert usd.name == "ABD DOLARI"
    assert usd.forex_buying == Decimal("42.6120")
    assert usd.banknote_selling == Decimal("42.7528")


def test_unit_100_is_normalised(bulletin_xml):
    jpy = parse_bulletin(bulletin_xml).get("JPY")
    assert jpy.unit == 100
    assert jpy.per_unit("forex_selling") == Decimal("0.275826")


def test_missing_values_are_none(bulletin_xml):
    xdr = parse_bulletin(bulletin_xml).get("XDR")
    assert xdr.forex_selling is None
    assert xdr.per_unit("forex_selling") is None
    assert xdr.name == "ÖZEL ÇEKME HAKKI (SDR)"


def test_unknown_currency_raises(bulletin_xml):
    with pytest.raises(KeyError):
        parse_bulletin(bulletin_xml).get("ABC")


def test_invalid_rate_type(bulletin_xml):
    with pytest.raises(ValueError):
        parse_bulletin(bulletin_xml).get("USD").per_unit("mid")


@pytest.mark.parametrize(
    "xml",
    [
        b"not xml",
        b"<Other/>",
        b"<Tarih_Date/>",
        b'<Tarih_Date Tarih="2026-12-11"/>',
        b'<Tarih_Date Tarih="11.12.2026"><Currency Kod="USD"><Unit>1</Unit><ForexBuying>abc</ForexBuying></Currency></Tarih_Date>',
    ],
)
def test_bad_documents_raise(xml):
    with pytest.raises(BulletinParseError):
        parse_bulletin(xml)
