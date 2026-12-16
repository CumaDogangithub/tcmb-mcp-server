"""Resmi tatil ve iş günü araçları."""

from __future__ import annotations

from mcp.server.mcpserver import MCPServer

from ..business_days import add_business_days as _add, business_days_between, is_business_day
from ..holidays import half_day_on, holiday_on, holidays_for_year, supported_years
from ._common import require_date, user_errors


def register(mcp: MCPServer) -> None:
    @mcp.tool()
    @user_errors
    def list_holidays(year: int, include_half_days: bool = True) -> dict:
        """Bir yılın Türkiye resmi tatillerini (dini bayramlar ve arifeler dahil) listeler."""
        holidays = holidays_for_year(year, include_half_days=include_half_days)
        return {
            "year": year,
            "count": len(holidays),
            "holidays": [h.to_dict() for h in holidays],
            "supported_years": supported_years(),
        }

    @mcp.tool()
    @user_errors
    def check_date(date: str) -> dict:
        """Bir günün iş günü, resmi tatil ya da yarım gün (arife) olup olmadığını söyler."""
        day = require_date(date)
        holiday = holiday_on(day)
        half = half_day_on(day)
        return {
            "date": day.isoformat(),
            "is_weekend": day.weekday() >= 5,
            "is_business_day": is_business_day(day),
            "holiday": holiday.to_dict() if holiday else None,
            "half_day": half.to_dict() if half else None,
        }

    @mcp.tool()
    @user_errors
    def add_business_days(date: str, days: int) -> dict:
        """Bir tarihe iş günü ekler/çıkarır (hafta sonları ve resmi tatiller atlanır)."""
        start = require_date(date)
        result = _add(start, days)
        return {"start": start.isoformat(), "days": days, "result": result.isoformat()}

    @mcp.tool()
    @user_errors
    def count_business_days(start: str, end: str) -> dict:
        """[start, end) aralığındaki iş günü sayısını verir (end hariç)."""
        a = require_date(start, "başlangıç")
        b = require_date(end, "bitiş")
        return {"start": a.isoformat(), "end": b.isoformat(), "business_days": business_days_between(a, b)}
