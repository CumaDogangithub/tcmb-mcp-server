"""Döviz kuru araçları."""

from __future__ import annotations

from decimal import Decimal

from mcp.server.mcpserver import MCPServer

from ..client import BulletinNotFound, TCMBClient
from ..models import RATE_FIELDS, Bulletin
from ..tax import money, to_decimal
from ._common import parse_date, today_tr, user_errors

_client: TCMBClient | None = None


def get_client() -> TCMBClient:
    global _client
    if _client is None:
        _client = TCMBClient()
    return _client


def set_client(client: TCMBClient | None) -> None:
    """Testlerde sahte istemci vermek için."""
    global _client
    _client = client


def load_bulletin(date_text: str | None) -> tuple[Bulletin, bool]:
    """İstenen günün bültenini döndürür; yoksa önceki iş gününe düşer.

    İkinci değer, önceki bir güne düşülüp düşülmediğini söyler.
    """
    client = get_client()
    requested = parse_date(date_text)
    today = today_tr()
    if requested is not None and requested > today:
        raise ValueError(f"Gelecek bir tarih için kur yok: {requested.isoformat()}")

    if requested is None:
        try:
            bulletin = client.fetch_bulletin(None)
        except BulletinNotFound:
            bulletin = client.bulletin_on_or_before(today)
        return bulletin, False

    bulletin = client.bulletin_on_or_before(requested)
    return bulletin, bulletin.date != requested


def _rate(bulletin: Bulletin, code: str, rate_type: str) -> Decimal:
    if code.upper() == "TRY":
        return Decimal(1)
    value = bulletin.get(code).per_unit(rate_type)
    if value is None:
        raise ValueError(f"{code.upper()} için {rate_type} kuru yayımlanmamış")
    return value


def register(mcp: MCPServer) -> None:
    @mcp.tool()
    @user_errors
    def get_exchange_rates(date: str | None = None, currencies: list[str] | None = None) -> dict:
        """TCMB gösterge niteliğindeki döviz kurlarını getirir.

        Args:
            date: YYYY-MM-DD ya da GG.AA.YYYY. Boşsa bugünkü bülten. Hafta sonu/tatil
                ise önceki iş gününün bülteni döner.
            currencies: Örn. ["USD", "EUR"]. Boşsa bültendeki tüm para birimleri.
        """
        bulletin, is_fallback = load_bulletin(date)
        codes = [c.upper() for c in currencies] if currencies else bulletin.codes
        return {
            "requested_date": date,
            "bulletin_date": bulletin.date.isoformat(),
            "bulletin_no": bulletin.bulletin_no,
            "is_fallback": is_fallback,
            "rates": [bulletin.get(code).to_dict() for code in codes],
        }

    @mcp.tool()
    @user_errors
    def convert_currency(
        amount: str,
        from_currency: str,
        to_currency: str = "TRY",
        date: str | None = None,
        rate_type: str = "forex_selling",
    ) -> dict:
        """TCMB kuruyla para birimi çevirir (TRY dahil, çapraz çevrim desteklenir).

        Args:
            amount: Çevrilecek tutar, örn. "1250.50".
            from_currency: Kaynak para birimi, örn. "USD".
            to_currency: Hedef para birimi, varsayılan "TRY".
            date: Kur tarihi; boşsa bugünkü bülten.
            rate_type: forex_buying, forex_selling, banknote_buying, banknote_selling.
        """
        if rate_type not in RATE_FIELDS:
            raise ValueError(f"Geçersiz kur tipi: {rate_type}. Geçerli tipler: {', '.join(RATE_FIELDS)}")
        value = to_decimal(amount)
        bulletin, is_fallback = load_bulletin(date)
        source = _rate(bulletin, from_currency, rate_type)
        target = _rate(bulletin, to_currency, rate_type)
        rate = source / target
        return {
            "amount": str(value),
            "from": from_currency.upper(),
            "to": to_currency.upper(),
            "rate": str(rate.quantize(Decimal("0.000001"))),
            "result": str(money(value * rate)),
            "rate_type": rate_type,
            "bulletin_date": bulletin.date.isoformat(),
            "is_fallback": is_fallback,
        }

    @mcp.tool()
    @user_errors
    def list_currencies(date: str | None = None) -> dict:
        """Bültende yayımlanan para birimlerini kod ve adlarıyla listeler."""
        bulletin, _ = load_bulletin(date)
        return {
            "bulletin_date": bulletin.date.isoformat(),
            "currencies": [{"code": r.code, "name": r.name, "unit": r.unit} for r in bulletin.rates.values()],
        }
