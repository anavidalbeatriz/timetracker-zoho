import csv
from datetime import date
from io import StringIO
from pathlib import Path
from typing import Any

from timetracker.models import parse_row_date, row_fingerprint

EXPECTED_COLUMNS = [
    "Date",
    "Client Name",
    "Project Name",
    "Job Name",
    "Employee Id",
    "Email ID",
    "First name",
    "Last name",
    "Work Item",
    "From time",
    "To time",
    "Timer Intervals",
    "Hour(s)",
    "Hours(HH:MM)",
    "Billing Status",
    "Approval Status",
    "Description",
]


def _read_csv_file(path: Path) -> tuple[list[str], list[dict[str, Any]], list[str]]:
    warnings: list[str] = []
    if not path.exists():
        return [], [], warnings

    with path.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames is None:
            warnings.append("CSV has no header row.")
            return [], [], warnings

        fieldnames = list(reader.fieldnames)
        missing = [c for c in EXPECTED_COLUMNS if c not in fieldnames]
        if missing:
            warnings.append(f"Missing expected columns: {', '.join(missing)}")

        rows: list[dict[str, Any]] = []
        for i, row in enumerate(reader, start=2):
            if not any((v or "").strip() for v in row.values()):
                continue
            if "Hour(s)" not in row:
                warnings.append(f"Line {i}: skipped (no Hour(s) column).")
                continue
            try:
                hours_raw = (row.get("Hour(s)") or "").strip()
                float(hours_raw)
            except (TypeError, ValueError):
                warnings.append(f"Line {i}: skipped (invalid Hour(s): {row.get('Hour(s)')!r}).")
                continue
            rows.append({k: (v if v is not None else "") for k, v in row.items()})

        return fieldnames, rows, warnings


def read_timelogs(
    path: Path,
    date_from: date | None = None,
    date_to: date | None = None,
) -> tuple[list[dict[str, Any]], list[str], dict[str, Any]]:
    _fieldnames, rows, warnings = _read_csv_file(path)
    filtered: list[dict[str, Any]] = []
    for row in rows:
        rd = parse_row_date(str(row.get("Date", "")))
        if rd is None:
            warnings.append(f"Skipped row with invalid Date: {row.get('Date')!r}")
            continue
        if date_from is not None and rd < date_from:
            continue
        if date_to is not None and rd > date_to:
            continue
        filtered.append(row)

    total_hours = 0.0
    for row in filtered:
        try:
            total_hours += float(str(row.get("Hour(s)", "0")).strip() or 0)
        except ValueError:
            pass

    stats = {
        "row_count": len(filtered),
        "total_hours": total_hours,
    }
    return filtered, warnings, stats


def existing_fingerprints(path: Path) -> set[str]:
    _, rows, _ = _read_csv_file(path)
    return {row_fingerprint(r) for r in rows}


def parse_csv_bytes(data: bytes) -> tuple[list[str], list[dict[str, Any]], list[str]]:
    warnings: list[str] = []
    text = data.decode("utf-8-sig")
    reader = csv.DictReader(StringIO(text))
    if reader.fieldnames is None:
        return [], [], ["Uploaded CSV has no header row."]

    fieldnames = list(reader.fieldnames)
    missing = [c for c in EXPECTED_COLUMNS if c not in fieldnames]
    if missing:
        warnings.append(f"Upload missing expected columns: {', '.join(missing)}")
        if len(missing) == len(EXPECTED_COLUMNS):
            return fieldnames, [], warnings

    rows: list[dict[str, Any]] = []
    for i, row in enumerate(reader, start=2):
        if not row:
            continue
        if not any((v or "").strip() for v in row.values()):
            continue
        if "Hour(s)" not in row:
            warnings.append(f"Upload line {i}: skipped (no Hour(s)).")
            continue
        try:
            float(str(row.get("Hour(s)", "")).strip() or 0)
        except ValueError:
            warnings.append(f"Upload line {i}: skipped (invalid Hour(s)).")
            continue
        clean = {k: (v if v is not None else "") for k, v in row.items()}
        rows.append(clean)

    return fieldnames, rows, warnings


def append_rows(
    path: Path,
    new_rows: list[dict[str, Any]],
    header_order: list[str] | None = None,
) -> tuple[int, int, list[str]]:
    warnings: list[str] = []
    path.parent.mkdir(parents=True, exist_ok=True)

    existing_fp = existing_fingerprints(path)
    to_write: list[dict[str, Any]] = []
    skipped = 0

    for row in new_rows:
        fp = row_fingerprint(row)
        if fp in existing_fp:
            skipped += 1
            continue
        existing_fp.add(fp)
        to_write.append(row)

    if not to_write:
        return 0, skipped, warnings

    _, existing_rows, _ = _read_csv_file(path)
    fieldnames = header_order or EXPECTED_COLUMNS
    if path.exists():
        with path.open(newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            if reader.fieldnames:
                fieldnames = list(reader.fieldnames)

    for col in EXPECTED_COLUMNS:
        if col not in fieldnames:
            fieldnames.append(col)

    all_rows = existing_rows + to_write
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        for r in all_rows:
            writer.writerow({k: r.get(k, "") for k in fieldnames})

    return len(to_write), skipped, warnings
