from datetime import date

from fastapi import FastAPI, File, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from timetracker.config import get_settings
from timetracker.csv_store import append_rows, parse_csv_bytes, read_timelogs
from timetracker.models import TimelogsResponse, UploadResponse

app = FastAPI(title="Timelogs API", version="0.1.0")
_settings = get_settings()
app.add_middleware(
    CORSMiddleware,
    allow_origins=_settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _parse_date_param(name: str, value: str | None) -> date | None:
    if value is None or value.strip() == "":
        return None
    try:
        y, m, d = value.strip().split("-", 2)
        return date(int(y), int(m), int(d))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=f"Invalid {name} date; use YYYY-MM-DD.") from e


@app.get("/api/timelogs", response_model=TimelogsResponse)
def get_timelogs(
    date_from: str | None = Query(None, alias="from"),
    date_to: str | None = Query(None, alias="to"),
) -> TimelogsResponse:
    settings = get_settings()
    path = settings.timelogs_csv_path
    df = _parse_date_param("from", date_from)
    dt = _parse_date_param("to", date_to)
    rows, warnings, stats = read_timelogs(path, date_from=df, date_to=dt)
    return TimelogsResponse(rows=rows, warnings=warnings, stats=stats)


@app.post("/api/timelogs", response_model=UploadResponse)
async def post_timelogs(file: UploadFile = File(...)) -> UploadResponse:
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Expected a .csv file.")
    data = await file.read()
    if not data:
        raise HTTPException(status_code=400, detail="Empty file.")
    fieldnames, new_rows, parse_warnings = parse_csv_bytes(data)
    settings = get_settings()
    path = settings.timelogs_csv_path
    appended, skipped, append_warnings = append_rows(path, new_rows, header_order=fieldnames)
    all_warnings = parse_warnings + append_warnings
    return UploadResponse(appended=appended, skipped=skipped, warnings=all_warnings)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
