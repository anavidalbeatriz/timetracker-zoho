import csv
from datetime import date
from pathlib import Path

from timetracker.csv_store import EXPECTED_COLUMNS, append_rows, parse_csv_bytes, read_timelogs
from timetracker.models import row_fingerprint


def _sample_row(**overrides: str) -> dict[str, str]:
    base = {
        "Date": "2026-04-01",
        "Client Name": "C",
        "Project Name": "P1",
        "Job Name": "J",
        "Employee Id": "e1",
        "Email ID": "a@b.c",
        "First name": "A",
        "Last name": "B",
        "Work Item": "Meeting",
        "From time": "09:00 AM",
        "To time": "10:00 AM",
        "Timer Intervals": "",
        "Hour(s)": "1.0",
        "Hours(HH:MM)": "01:00",
        "Billing Status": "Billable",
        "Approval Status": "Not Submitted",
        "Description": "",
    }
    base.update(overrides)
    return base


def test_row_fingerprint_stable() -> None:
    r = _sample_row()
    assert row_fingerprint(r) == row_fingerprint(r.copy())


def test_read_timelogs_date_filter(tmp_path: Path) -> None:
    p = tmp_path / "t.csv"
    with p.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=EXPECTED_COLUMNS)
        w.writeheader()
        w.writerow(_sample_row(Date="2026-04-01", **{"Hour(s)": "2.0"}))
        w.writerow(_sample_row(Date="2026-04-10", **{"Hour(s)": "3.0"}))

    rows, warnings, stats = read_timelogs(
        p,
        date_from=date(2026, 4, 5),
        date_to=date(2026, 4, 30),
    )
    assert len(rows) == 1
    assert stats["row_count"] == 1
    assert stats["total_hours"] == 3.0
    assert not warnings


def test_append_dedup(tmp_path: Path) -> None:
    p = tmp_path / "t.csv"
    r1 = _sample_row()
    appended, skipped, _ = append_rows(p, [r1])
    assert appended == 1
    assert skipped == 0

    appended2, skipped2, _ = append_rows(p, [r1.copy()])
    assert appended2 == 0
    assert skipped2 == 1


def test_parse_csv_bytes_utf8_bom() -> None:
    header = ",".join(EXPECTED_COLUMNS)
    line = ",".join(
        [
            "2026-04-01",
            "C",
            "P",
            "J",
            "e",
            "a@b.c",
            "A",
            "B",
            "W",
            "09:00 AM",
            "10:00 AM",
            "",
            "1.5",
            "01:30",
            "Billable",
            "Not Submitted",
            "",
        ]
    )
    raw = f"\ufeff{header}\n{line}\n".encode("utf-8")
    fieldnames, rows, warnings = parse_csv_bytes(raw)
    assert len(rows) == 1
    assert rows[0]["Hour(s)"] == "1.5"
    assert fieldnames
