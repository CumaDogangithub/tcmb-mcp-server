from __future__ import annotations

import functools
from collections.abc import Callable
from datetime import date, datetime, timedelta, timezone
from typing import TypeVar

from mcp.server.mcpserver.exceptions import ToolError

F = TypeVar("F", bound=Callable)

# Türkiye 2016'dan beri yıl boyu UTC+3 kullanır.
TR_TZ = timezone(timedelta(hours=3), name="TRT")


def today_tr() -> date:
    return datetime.now(TR_TZ).date()


def parse_date(value: str | None, field: str = "tarih") -> date | None:
    """``YYYY-MM-DD`` ya da ``GG.AA.YYYY`` biçimindeki tarihi okur."""
    if value is None or str(value).strip() == "":
        return None
    text = str(value).strip()
    for fmt in ("%Y-%m-%d", "%d.%m.%Y", "%d/%m/%Y"):
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            continue
    raise ValueError(f"{field} anlaşılamadı: {text!r}. Örnek: 2026-12-11 ya da 11.12.2026")


def require_date(value: str | None, field: str = "tarih") -> date:
    parsed = parse_date(value, field)
    if parsed is None:
        raise ValueError(f"{field} gerekli")
    return parsed


def user_errors(fn: F) -> F:
    """Beklenen hataları (geçersiz girdi, bülten yok vb.) modele okunabilir mesajla iletir.

    MCPServer beklenmeyen istisnaların metnini istemciye göstermez; ``ToolError``
    ise mesajıyla birlikte döner.
    """

    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except ToolError:
            raise
        except (ValueError, LookupError, RuntimeError) as exc:
            message = exc.args[0] if isinstance(exc, KeyError) and exc.args else str(exc)
            raise ToolError(message) from exc

    return wrapper  # type: ignore[return-value]
