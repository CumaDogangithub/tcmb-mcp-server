from __future__ import annotations

from pathlib import Path

import httpx
import pytest

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture
def bulletin_xml() -> bytes:
    return (FIXTURES / "bulletin_20261211.xml").read_bytes()


class FakeTCMB:
    """URL -> yanıt eşlemesi tutan sahte TCMB sunucusu."""

    def __init__(self, pages: dict[str, bytes] | None = None):
        self.pages = pages or {}
        self.requests: list[str] = []

    def handler(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request.url.path)
        body = self.pages.get(request.url.path)
        if body is None:
            return httpx.Response(404, text="Not Found")
        return httpx.Response(200, content=body)

    def http_client(self) -> httpx.Client:
        return httpx.Client(transport=httpx.MockTransport(self.handler), base_url="https://tcmb.test")


@pytest.fixture
def fake_tcmb(bulletin_xml) -> FakeTCMB:
    return FakeTCMB({"/kurlar/202612/11122026.xml": bulletin_xml, "/kurlar/today.xml": bulletin_xml})
