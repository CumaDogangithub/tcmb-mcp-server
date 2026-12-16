"""TCMB kur bültenlerini indiren HTTP istemcisi."""

from __future__ import annotations

from datetime import date

import httpx

from .models import Bulletin
from .parser import parse_bulletin

DEFAULT_BASE_URL = "https://www.tcmb.gov.tr/kurlar"


class BulletinNotFound(LookupError):
    """İstenen gün için bülten yayımlanmamış (hafta sonu, tatil ya da gelecek tarih)."""


class TCMBError(RuntimeError):
    """TCMB'ye ulaşılamadı ya da beklenmeyen yanıt döndü."""


def bulletin_url(day: date | None, base_url: str = DEFAULT_BASE_URL) -> str:
    """Bugün için ``today.xml``, geçmiş günler için arşiv adresini döndürür.

    Arşiv biçimi: ``/kurlar/YYYYMM/DDMMYYYY.xml``
    """
    if day is None:
        return f"{base_url}/today.xml"
    return f"{base_url}/{day:%Y%m}/{day:%d%m%Y}.xml"


class TCMBClient:
    def __init__(
        self,
        http: httpx.Client | None = None,
        base_url: str = DEFAULT_BASE_URL,
        timeout: float = 10.0,
    ):
        self.base_url = base_url.rstrip("/")
        self._http = http or httpx.Client(timeout=timeout, headers={"User-Agent": "tcmb-mcp-server"})

    def fetch_bulletin(self, day: date | None = None) -> Bulletin:
        url = bulletin_url(day, self.base_url)
        try:
            response = self._http.get(url)
        except httpx.HTTPError as exc:
            raise TCMBError(f"TCMB'ye bağlanılamadı: {exc}") from exc
        if response.status_code == 404:
            raise BulletinNotFound(f"{day or 'bugün'} için bülten yok")
        if response.status_code != 200:
            raise TCMBError(f"TCMB beklenmeyen yanıt verdi: HTTP {response.status_code}")
        return parse_bulletin(response.content)

    def close(self) -> None:
        self._http.close()
