# Timelogs CSV dashboard

Local dashboard for Zoho-style `Timelogs.csv`: date filters, pie charts by project and work item, and CSV upload to append rows.

> **Sample data:** the `Timelogs.csv` in this repository is **synthetic**. Client names, projects, employee id and email are placeholders — no real timesheet is published.

## Quick start

See [Development](#development) below.

## Configuration

| Variable | Description |
|----------|-------------|
| `TIMELOGS_CSV_PATH` | Path to the CSV file (default: `Timelogs.csv` in the project root). Use an absolute path if you run the API from another working directory. |

The API listens on **port 8010** by default (`127.0.0.1`). CORS allows the Vite dev origins `http://127.0.0.1:5173` and `http://localhost:5173`.

## Development

### Backend (Poetry)

```bash
poetry install
poetry run uvicorn timetracker.main:app --reload --host 127.0.0.1 --port 8010
```

### Frontend (Vite)

```bash
cd client && npm install && npm run dev
```

Open the Vite URL (usually `http://127.0.0.1:5173`). API requests to `/api` are proxied to `http://127.0.0.1:8010`.

### Tests

```bash
poetry run pytest
```

## License

[MIT](LICENSE)
