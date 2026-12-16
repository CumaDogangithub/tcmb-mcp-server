from datetime import date

import httpx
import pytest

from tcmb_mcp.client import BulletinNotFound, TCMBClient, TCMBError, bulletin_url


def test_bulletin_url():
    assert bulletin_url(None) == "https://www.tcmb.gov.tr/kurlar/today.xml"
    assert bulletin_url(date(2026, 1, 5)) == "https://www.tcmb.gov.tr/kurlar/202601/05012026.xml"


def test_fetches_archive(fake_tcmb):
    client = TCMBClient(http=fake_tcmb.http_client(), base_url="https://tcmb.test/kurlar")
    bulletin = client.fetch_bulletin(date(2026, 12, 11))
    assert bulletin.date == date(2026, 12, 11)
    assert fake_tcmb.requests == ["/kurlar/202612/11122026.xml"]


def test_404_raises_not_found(fake_tcmb):
    client = TCMBClient(http=fake_tcmb.http_client(), base_url="https://tcmb.test/kurlar")
    with pytest.raises(BulletinNotFound):
        client.fetch_bulletin(date(2026, 12, 13))


def test_server_error_raises():
    http = httpx.Client(transport=httpx.MockTransport(lambda r: httpx.Response(503)))
    client = TCMBClient(http=http, base_url="https://tcmb.test/kurlar")
    with pytest.raises(TCMBError):
        client.fetch_bulletin()
