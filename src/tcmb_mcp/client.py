"""TCMB kur bültenlerini indiren HTTP istemcisi."""

from __future__ import annotations

from datetime import date, timedelta

import httpx

from .cache import TTLCache
from .models import Bulletin
from .parser import parse_bulletin

DEFAULT_BASE_URL = "https://www.tcmb.gov.tr/kurlar"
MAX_LOOKBACK_DAYS = 10
TODAY_TTL = 15 * 60  # bugünkü bülten gün içinde bir kez yayımlanır, kısa tutulur
ARCHIVE_TTL = 24 * 60 * 60  # geçmiş bültenler değişmez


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
        cache: TTLCache[Bulletin] | None = None,
    ):
        self.base_url = base_url.rstrip("/")
        self._http = http or httpx.Client(timeout=timeout, headers={"User-Agent": "tcmb-mcp-server"})
        self._cache: TTLCache[Bulletin] = cache or TTLCache(ARCHIVE_TTL)
        self.request_count = 0

    def fetch_bulletin(self, day: date | None = None) -> Bulletin:
        key = day.isoformat() if day else "today"
        cached = self._cache.get(key)
        if cached is not None:
            return cached

        url = bulletin_url(day, self.base_url)
        self.request_count += 1
        try:
            response = self._http.get(url)
        except httpx.HTTPError as exc:
            raise TCMBError(f"TCMB'ye bağlanılamadı: {exc}") from exc
        if response.status_code == 404:
            raise BulletinNotFound(f"{day or 'bugün'} için bülten yok")
        if response.status_code != 200:
            raise TCMBError(f"TCMB beklenmeyen yanıt verdi: HTTP {response.status_code}")

        bulletin = parse_bulletin(response.content)
        self._cache.set(key, bulletin, ttl_seconds=TODAY_TTL if day is None else ARCHIVE_TTL)
        return bulletin

    def bulletin_on_or_before(self, day: date, max_lookback: int = MAX_LOOKBACK_DAYS) -> Bulletin:
        """``day`` gününe ait bülteni, yoksa ondan önceki en yakın bülteni döndürür.

        Hafta sonu ve resmi tatillerde TCMB bülten yayımlamaz; bu durumda
        bir önceki iş gününün kurları geçerlidir.
        """
        current = day
        for _ in range(max_lookback + 1):
            if current.weekday() < 5:
                try:
                    return self.fetch_bulletin(current)
                except BulletinNotFound:
                    pass
            current -= timedelta(days=1)
        raise BulletinNotFound(f"{day} ve önceki {max_lookback} gün için bülten bulunamadı")

    def close(self) -> None:
        self._http.close()
