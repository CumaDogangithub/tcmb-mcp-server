import asyncio
import json
from datetime import date

import pytest
from mcp.server.mcpserver.exceptions import ToolError

from tcmb_mcp.client import TCMBClient
from tcmb_mcp.server import create_server
from tcmb_mcp.tools import rates


@pytest.fixture
def server(fake_tcmb, monkeypatch):
    rates.set_client(TCMBClient(http=fake_tcmb.http_client(), base_url="https://tcmb.test/kurlar"))
    monkeypatch.setattr(rates, "today_tr", lambda: date(2026, 12, 14))
    yield create_server()
    rates.set_client(None)


def call(server, name, **args):
    result = asyncio.run(server.call_tool(name, args))
    return json.loads(result.content[0].text)


def test_lists_all_tools(server):
    names = {t.name for t in asyncio.run(server.list_tools())}
    assert names == {
        "get_exchange_rates",
        "convert_currency",
        "list_currencies",
        "list_holidays",
        "check_date",
        "add_business_days",
        "count_business_days",
        "calculate_vat",
        "calculate_vat_withholding",
        "calculate_withholding",
        "list_tax_rates",
    }


def test_get_rates_weekend_fallback(server):
    data = call(server, "get_exchange_rates", date="2026-12-13", currencies=["usd", "EUR"])
    assert data["bulletin_date"] == "2026-12-11"
    assert data["is_fallback"] is True
    assert [r["code"] for r in data["rates"]] == ["USD", "EUR"]


def test_convert_to_try(server):
    data = call(server, "convert_currency", amount="100", from_currency="USD", date="11.12.2026")
    assert data["result"] == "4268.88"
    assert data["is_fallback"] is False


def test_cross_conversion(server):
    data = call(server, "convert_currency", amount="1000", from_currency="EUR", to_currency="USD", date="2026-12-11")
    assert data["result"] == "1169.88"


def test_future_date_is_rejected(server):
    with pytest.raises(ToolError, match="Gelecek bir tarih"):
        call(server, "get_exchange_rates", date="2027-01-04")


def test_unknown_currency_message_reaches_model(server):
    with pytest.raises(ToolError, match="ABC bu bültende yok"):
        call(server, "convert_currency", amount="1", from_currency="ABC", date="2026-12-11")


def test_bad_tax_input_message(server):
    with pytest.raises(ToolError, match="Geçersiz KDV oranı"):
        call(server, "calculate_vat", amount="100", rate="18")


def test_check_date_tool(server):
    data = call(server, "check_date", date="2026-10-29")
    assert data["is_business_day"] is False
    assert data["holiday"]["name"] == "Cumhuriyet Bayramı"


def test_business_day_tools(server):
    assert call(server, "add_business_days", date="2026-05-26", days=1)["result"] == "2026-06-01"
    assert call(server, "count_business_days", start="2026-12-07", end="2026-12-14")["business_days"] == 5


def test_tax_tools(server):
    assert call(server, "calculate_vat", amount="1200", includes_vat=True)["vat"] == "200.00"
    assert call(server, "calculate_withholding", amount="10000", vat_rate="20")["total_payable"] == "10000.00"
    assert "kira" in call(server, "list_tax_rates")["withholding_rates"]
