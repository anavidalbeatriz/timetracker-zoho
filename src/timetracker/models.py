from datetime import date
from typing import Any

from pydantic import BaseModel


class TimelogsResponse(BaseModel):
    rows: list[dict[str, Any]]
    warnings: list[str] = []
    stats: dict[str, Any]


class UploadResponse(BaseModel):
    appended: int
    skipped: int
    warnings: list[str] = []


def row_fingerprint(row: dict[str, Any]) -> str:
    parts = [
        str(row.get("Date", "")).strip(),
        str(row.get("Project Name", "")).strip(),
        str(row.get("Work Item", "")).strip(),
        str(row.get("From time", "")).strip(),
        str(row.get("To time", "")).strip(),
        str(row.get("Email ID", "")).strip(),
        str(row.get("Hour(s)", "")).strip(),
    ]
    return "|".join(parts)


def parse_row_date(s: str) -> date | None:
    s = (s or "").strip()
    if not s:
        return None
    try:
        y, m, d = s.split("-", 2)
        return date(int(y), int(m), int(d))
    except (ValueError, AttributeError):
        return None
