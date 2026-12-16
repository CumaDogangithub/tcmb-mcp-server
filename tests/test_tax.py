from decimal import Decimal

import pytest

from tcmb_mcp.tax import calculate_vat, calculate_vat_withholding, calculate_withholding


def test_vat_added_on_net():
    r = calculate_vat("1000", 20)
    assert (r.net, r.vat, r.gross) == (Decimal("1000.00"), Decimal("200.00"), Decimal("1200.00"))


def test_vat_extracted_from_gross():
    r = calculate_vat("1200", 20, includes_vat=True)
    assert (r.net, r.vat) == (Decimal("1000.00"), Decimal("200.00"))


def test_vat_rounding_stays_consistent():
    r = calculate_vat("99.99", 10, includes_vat=True)
    assert r.net + r.vat == r.gross == Decimal("99.99")
    assert r.net == Decimal("90.90")


def test_vat_accepts_comma_decimal():
    assert calculate_vat("10,50", 1).vat == Decimal("0.11")


@pytest.mark.parametrize("amount, rate", [("-1", 20), ("100", 18), ("abc", 20), ("NaN", 20)])
def test_vat_rejects_bad_input(amount, rate):
    with pytest.raises(ValueError):
        calculate_vat(amount, rate)


def test_vat_custom_rate():
    assert calculate_vat("100", 8, allow_custom_rate=True).vat == Decimal("8.00")


def test_vat_withholding_5_10():
    r = calculate_vat_withholding("10000", 20, "5/10")
    assert r.vat == Decimal("2000.00")
    assert r.withheld_vat == Decimal("1000.00")
    assert r.payable_to_seller == Decimal("11000.00")


def test_vat_withholding_bad_ratio():
    with pytest.raises(ValueError):
        calculate_vat_withholding("100", 20, "6/10")


def test_freelance_receipt_from_gross():
    r = calculate_withholding("10000", "serbest_meslek", vat_rate=20)
    assert r.withholding == Decimal("2000.00")
    assert r.net == Decimal("8000.00")
    assert r.vat == Decimal("2000.00")
    assert r.total_payable == Decimal("10000.00")


def test_rent_from_net_is_grossed_up():
    r = calculate_withholding("8000", "kira", amount_is_net=True)
    assert r.gross == Decimal("10000.00")
    assert r.withholding == Decimal("2000.00")


def test_custom_withholding_rate():
    r = calculate_withholding("1000", None, rate="15")
    assert r.income_type == "ozel" and r.withholding == Decimal("150.00")


def test_unknown_income_type():
    with pytest.raises(ValueError):
        calculate_withholding("1000", "maas")
