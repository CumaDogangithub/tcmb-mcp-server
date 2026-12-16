from datetime import date

import httpx
import pytest

from tcmb_mcp.cache import TTLCache
from tcmb_mcp.client import BulletinNotFound, TCMBClient, TCMBError, bulletin_url


def make_client(fake):
    return TCMBClient(http=fake.http_client(), base_url="https://tcmb.test/kurlar")


def test_bulletin_url():
    assert bulletin_url(None) == "https://www.tcmb.gov.tr/kurlar/today.xml"
    assert bulletin_url(date(2026, 1, 5)) == "https://www.tcmb.gov.tr/kurlar/202601/05012026.xml"


def test_fetches_archive(fake_tcmb):
    bulletin = make_client(fake_tcmb).fetch_bulletin(date(2026, 12, 11))
    assert bulletin.date == date(2026, 12, 11)
    assert fake_tcmb.requests == ["/kurlar/202612/11122026.xml"]


def test_404_raises_not_found(fake_tcmb):
    with pytest.raises(BulletinNotFound):
        make_client(fake_tcmb).fetch_bulletin(date(2026, 12, 13))


def test_server_error_raises():
    http = httpx.Client(transport=httpx.MockTransport(lambda r: httpx.Response(503)))
    client = TCMBClient(http=http, base_url="https://tcmb.test/kurlar")
    with pytest.raises(TCMBError):
        client.fetch_bulletin()


def test_connection_error_raises():
    def boom(request):
        raise httpx.ConnectError("no route")

    client = TCMBClient(http=httpx.Client(transport=httpx.MockTransport(boom)), base_url="https://tcmb.test/kurlar")
    with pytest.raises(TCMBError):
        client.fetch_bulletin()


def test_weekend_falls_back_to_friday(fake_tcmb):
    # 13 Aralık 2026 Pazar -> 11 Aralık Cuma
    bulletin = make_client(fake_tcmb).bulletin_on_or_before(date(2026, 12, 13))
    assert bulletin.date == date(2026, 12, 11)
    # Hafta sonu günleri için istek atılmaz
    assert fake_tcmb.requests == ["/kurlar/202612/11122026.xml"]


def test_fallback_gives_up(fake_tcmb):
    with pytest.raises(BulletinNotFound):
        make_client(fake_tcmb).bulletin_on_or_before(date(2026, 11, 20), max_lookback=3)


def test_archive_results_are_cached(fake_tcmb):
    client = make_client(fake_tcmb)
    client.fetch_bulletin(date(2026, 12, 11))
    client.fetch_bulletin(date(2026, 12, 11))
    assert client.request_count == 1


def test_ttl_cache_expires():
    now = [0.0]
    cache = TTLCache(10, clock=lambda: now[0])
    cache.set("a", 1)
    assert cache.get("a") == 1
    now[0] = 10.0
    assert cache.get("a") is None


def test_ttl_cache_evicts_oldest():
    now = [0.0]
    cache = TTLCache(100, max_items=2, clock=lambda: now[0])
    cache.set("a", 1)
    now[0] = 1
    cache.set("b", 2)
    cache.set("c", 3)
    assert cache.get("a") is None
    assert cache.get("b") == 2 and cache.get("c") == 3
