import { useCallback, useEffect, useMemo, useState } from 'react'
import {
  Cell,
  Legend,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
} from 'recharts'
import { aggregateBy } from './aggregate'
import type { TimelogRow, TimelogsApiResponse, UploadApiResponse } from './types'
import './App.css'

const PIE_COLORS = [
  '#2563eb',
  '#059669',
  '#d97706',
  '#dc2626',
  '#7c3aed',
  '#db2777',
  '#0d9488',
  '#4f46e5',
]

async function fetchTimelogs(from: string, to: string): Promise<TimelogsApiResponse> {
  const params = new URLSearchParams()
  if (from) params.set('from', from)
  if (to) params.set('to', to)
  const q = params.toString()
  const url = q ? `/api/timelogs?${q}` : '/api/timelogs'
  const res = await fetch(url)
  if (!res.ok) {
    const text = await res.text()
    throw new Error(text || res.statusText)
  }
  return res.json() as Promise<TimelogsApiResponse>
}

async function uploadTimelogs(file: File): Promise<UploadApiResponse> {
  const body = new FormData()
  body.append('file', file)
  const res = await fetch('/api/timelogs', {
    method: 'POST',
    body,
  })
  if (!res.ok) {
    const text = await res.text()
    throw new Error(text || res.statusText)
  }
  return res.json() as Promise<UploadApiResponse>
}

function App() {
  const [rows, setRows] = useState<TimelogRow[]>([])
  const [stats, setStats] = useState({ row_count: 0, total_hours: 0 })
  const [warnings, setWarnings] = useState<string[]>([])
  const [dateFrom, setDateFrom] = useState('')
  const [dateTo, setDateTo] = useState('')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [uploadMessage, setUploadMessage] = useState<string | null>(null)
  const [uploadError, setUploadError] = useState<string | null>(null)

  const load = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const data = await fetchTimelogs(dateFrom, dateTo)
      setRows(data.rows)
      setStats(data.stats)
      setWarnings(data.warnings)
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Failed to load timelogs')
      setRows([])
    } finally {
      setLoading(false)
    }
  }, [dateFrom, dateTo])

  useEffect(() => {
    void load()
  }, [load])

  const byProject = useMemo(() => aggregateBy(rows, 'Project Name'), [rows])
  const byWorkItem = useMemo(() => aggregateBy(rows, 'Work Item'), [rows])

  const onUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    e.target.value = ''
    if (!file) return
    setUploadError(null)
    setUploadMessage(null)
    try {
      const result = await uploadTimelogs(file)
      setUploadMessage(
        `Added ${result.appended} row(s); skipped ${result.skipped} duplicate(s).`,
      )
      if (result.warnings.length) {
        setUploadMessage(
          (prev) =>
            `${prev ?? ''} Warnings: ${result.warnings.slice(0, 5).join('; ')}${
              result.warnings.length > 5 ? '…' : ''
            }`,
        )
      }
      await load()
    } catch (err) {
      setUploadError(err instanceof Error ? err.message : 'Upload failed')
    }
  }

  return (
    <div className="app">
      <header className="header">
        <h1>Timelogs</h1>
        <p className="subtitle">
          Hours from your CSV, split by project and work item.
        </p>
      </header>

      <section className="toolbar">
        <div className="filters">
          <label>
            From
            <input
              type="date"
              value={dateFrom}
              onChange={(e) => setDateFrom(e.target.value)}
            />
          </label>
          <label>
            To
            <input
              type="date"
              value={dateTo}
              onChange={(e) => setDateTo(e.target.value)}
            />
          </label>
          <button type="button" className="secondary" onClick={() => void load()}>
            Refresh
          </button>
        </div>
        <label className="upload">
          <span className="upload-label">Add CSV (append)</span>
          <input type="file" accept=".csv" onChange={onUpload} />
        </label>
      </section>

      {uploadMessage && <p className="notice success">{uploadMessage}</p>}
      {uploadError && <p className="notice error">{uploadError}</p>}
      {error && <p className="notice error">{error}</p>}
      {warnings.length > 0 && (
        <p className="notice warn">
          {warnings.slice(0, 8).join(' ')}
          {warnings.length > 8 ? '…' : ''}
        </p>
      )}

      <section className="stats">
        {loading ? (
          <p>Loading…</p>
        ) : (
          <>
            <span>
              <strong>{stats.row_count}</strong> entries
            </span>
            <span>
              <strong>{stats.total_hours.toFixed(2)}</strong> hours (in range)
            </span>
          </>
        )}
      </section>

      <div className="charts">
        <ChartCard title="By project" data={byProject} empty={!loading && rows.length === 0} />
        <ChartCard title="By work item" data={byWorkItem} empty={!loading && rows.length === 0} />
      </div>
    </div>
  )
}

function ChartCard({
  title,
  data,
  empty,
}: {
  title: string
  data: { name: string; value: number }[]
  empty: boolean
}) {
  if (empty) {
    return (
      <div className="chart-card">
        <h2>{title}</h2>
        <p className="empty">No rows in this date range.</p>
      </div>
    )
  }

  return (
    <div className="chart-card">
      <h2>{title}</h2>
      <div className="chart-wrap">
        <ResponsiveContainer width="100%" height={320}>
          <PieChart>
            <Pie
              data={data}
              dataKey="value"
              nameKey="name"
              cx="50%"
              cy="50%"
              innerRadius={48}
              outerRadius={110}
              paddingAngle={1}
              label={({ name, percent }) =>
                `${name ?? ''}: ${((percent ?? 0) * 100).toFixed(0)}%`
              }
            >
              {data.map((entry, i) => (
                <Cell
                  key={`${entry.name}-${i}`}
                  fill={PIE_COLORS[i % PIE_COLORS.length]}
                />
              ))}
            </Pie>
            <Tooltip
              formatter={(value) => [
                `${Number(value ?? 0).toFixed(2)} h`,
                'Hours',
              ]}
            />
            <Legend />
          </PieChart>
        </ResponsiveContainer>
      </div>
    </div>
  )
}

export default App
